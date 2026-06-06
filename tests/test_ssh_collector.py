import base64
from unittest.mock import MagicMock, patch

import pytest

from kobo.collectors.ssh.collector import collect_db
from kobo.collectors.ssh.exceptions import SuspiciousFileSizeError, DownloadError
from kobo.collectors.exceptions import DeviceUnreachableError


FAKE_TAG = "aabbcc"
FAKE_START = f"S_{FAKE_TAG}"
FAKE_END = f"E_{FAKE_TAG}"


def _make_recv_buffer(data: bytes) -> bytes:
    """Construct the SSH channel buffer that collect_db expects to receive."""
    b64 = base64.b64encode(data).decode()
    # The shell echoes the sent command back (containing start and end once each),
    # then outputs start, base64 data, and end marker 3 more times.
    # download_file requires count(start) >= 2 and count(end) >= 3.
    text = (
        f"echo {FAKE_START}; base64 /path; echo {FAKE_END}\n"
        f"{FAKE_START}\n{b64}\n{FAKE_END}\n{FAKE_END}\n{FAKE_END}\n"
    )
    return text.encode("latin-1")


def _channel_mock(recv_data: bytes) -> MagicMock:
    channel = MagicMock()
    channel.recv.side_effect = [recv_data, b""]
    return channel


def _client_mock(channel: MagicMock) -> MagicMock:
    ssh = MagicMock()
    ssh.invoke_shell.return_value = channel
    ssh.__enter__ = MagicMock(return_value=ssh)
    ssh.__exit__ = MagicMock(return_value=False)
    return ssh


@pytest.fixture
def large_db_bytes() -> bytes:
    return b"\x53\x51\x4c\x69" + b"\x00" * (2048 - 4)  # SQLite-like header + padding


class TestCollectDb:
    @patch("kobo.collectors.ssh.collector.is_reachable", return_value=False)
    def test_raises_device_unreachable_when_host_not_reachable(
        self, _mock_reach, device
    ):
        with pytest.raises(DeviceUnreachableError, match="192.168.1.42"):
            collect_db(device)

    @patch("kobo.collectors.ssh.collector.is_reachable", return_value=False)
    def test_unreachable_error_message_includes_port(self, _mock_reach, device):
        with pytest.raises(DeviceUnreachableError, match=str(device.port)):
            collect_db(device)

    @patch("kobo.collectors.ssh.network.secrets.token_hex", return_value=FAKE_TAG)
    @patch("kobo.collectors.ssh.collector.open_client")
    @patch("kobo.collectors.ssh.collector.is_reachable", return_value=True)
    def test_creates_temp_file_when_dest_is_none(
        self, _reach, mock_open_client, _token, device, large_db_bytes
    ):
        channel = _channel_mock(_make_recv_buffer(large_db_bytes))
        mock_open_client.return_value = _client_mock(channel)

        result = collect_db(device)

        assert result.exists()
        assert result.suffix == ".sqlite"
        result.unlink()

    @patch("kobo.collectors.ssh.network.secrets.token_hex", return_value=FAKE_TAG)
    @patch("kobo.collectors.ssh.collector.open_client")
    @patch("kobo.collectors.ssh.collector.is_reachable", return_value=True)
    def test_writes_to_provided_dest(
        self, _reach, mock_open_client, _token, device, large_db_bytes, tmp_path
    ):
        dest = tmp_path / "kobo.sqlite"
        channel = _channel_mock(_make_recv_buffer(large_db_bytes))
        mock_open_client.return_value = _client_mock(channel)

        result = collect_db(device, dest=dest)

        assert result == dest
        assert dest.exists()

    @patch("kobo.collectors.ssh.network.secrets.token_hex", return_value=FAKE_TAG)
    @patch("kobo.collectors.ssh.collector.open_client")
    @patch("kobo.collectors.ssh.collector.is_reachable", return_value=True)
    def test_written_data_matches_original(
        self, _reach, mock_open_client, _token, device, large_db_bytes, tmp_path
    ):
        dest = tmp_path / "kobo.sqlite"
        channel = _channel_mock(_make_recv_buffer(large_db_bytes))
        mock_open_client.return_value = _client_mock(channel)

        collect_db(device, dest=dest)

        assert dest.read_bytes() == large_db_bytes

    @patch("kobo.collectors.ssh.network.secrets.token_hex", return_value=FAKE_TAG)
    @patch("kobo.collectors.ssh.collector.open_client")
    @patch("kobo.collectors.ssh.collector.is_reachable", return_value=True)
    def test_raises_suspicious_file_size_when_data_too_small(
        self, _reach, mock_open_client, _token, device, tmp_path
    ):
        small_data = b"x" * 512  # below the 1024-byte threshold
        dest = tmp_path / "kobo.sqlite"
        channel = _channel_mock(_make_recv_buffer(small_data))
        mock_open_client.return_value = _client_mock(channel)

        with pytest.raises(SuspiciousFileSizeError, match="192.168.1.42"):
            collect_db(device, dest=dest)

    @patch("kobo.collectors.ssh.network.secrets.token_hex", return_value=FAKE_TAG)
    @patch("kobo.collectors.ssh.collector.open_client")
    @patch("kobo.collectors.ssh.collector.is_reachable", return_value=True)
    def test_channel_timeout_is_set_from_device(
        self, _reach, mock_open_client, _token, device, large_db_bytes, tmp_path
    ):
        dest = tmp_path / "kobo.sqlite"
        channel = _channel_mock(_make_recv_buffer(large_db_bytes))
        ssh = _client_mock(channel)
        mock_open_client.return_value = ssh

        collect_db(device, dest=dest)

        channel.settimeout.assert_called_once_with(device.timeout)

    @patch("kobo.collectors.ssh.network.secrets.token_hex", return_value=FAKE_TAG)
    @patch("kobo.collectors.ssh.collector.open_client")
    @patch("kobo.collectors.ssh.collector.is_reachable", return_value=True)
    def test_send_command_includes_db_path(
        self, _reach, mock_open_client, _token, device, large_db_bytes, tmp_path
    ):
        dest = tmp_path / "kobo.sqlite"
        channel = _channel_mock(_make_recv_buffer(large_db_bytes))
        ssh = _client_mock(channel)
        mock_open_client.return_value = ssh

        collect_db(device, dest=dest)

        sent = channel.send.call_args[0][0]
        assert device.remote_db_path in sent

    @patch("kobo.collectors.ssh.network.secrets.token_hex", return_value=FAKE_TAG)
    @patch("kobo.collectors.ssh.collector.open_client")
    @patch("kobo.collectors.ssh.collector.is_reachable", return_value=True)
    def test_recv_loop_stops_on_empty_chunk(
        self, _reach, mock_open_client, _token, device, tmp_path
    ):
        """Loop exits early when recv returns empty bytes even with fewer than 3 end markers."""
        partial_data = b"x" * 2048
        b64 = base64.b64encode(partial_data).decode()
        # Only 1 end marker — loop should stop when recv returns b""
        incomplete_buffer = f"{FAKE_START}\n{b64}\n{FAKE_END}\n".encode("latin-1")

        dest = tmp_path / "kobo.sqlite"
        channel = MagicMock()
        channel.recv.side_effect = [incomplete_buffer, b""]
        ssh = _client_mock(channel)
        mock_open_client.return_value = ssh

        # Should not hang; may raise DownloadError (missing markers) or SuspiciousFileSizeError
        try:
            collect_db(device, dest=dest)
        except DownloadError, SuspiciousFileSizeError:
            pass
