import socket
from unittest.mock import MagicMock, patch


from kobo.collectors.ssh.network import is_reachable, open_client


class TestIsReachable:
    def test_returns_true_when_connection_succeeds(self):
        with patch("kobo.collectors.ssh.network.socket.create_connection") as mock_conn:
            mock_conn.return_value.__enter__ = MagicMock(return_value=MagicMock())
            mock_conn.return_value.__exit__ = MagicMock(return_value=False)
            assert is_reachable("192.168.1.42") is True

    def test_returns_false_on_timeout(self):
        with patch(
            "kobo.collectors.ssh.network.socket.create_connection",
            side_effect=socket.timeout,
        ):
            assert is_reachable("192.168.1.42") is False

    def test_returns_false_on_connection_refused(self):
        with patch(
            "kobo.collectors.ssh.network.socket.create_connection",
            side_effect=ConnectionRefusedError,
        ):
            assert is_reachable("192.168.1.42") is False

    def test_returns_false_on_oserror(self):
        with patch(
            "kobo.collectors.ssh.network.socket.create_connection", side_effect=OSError
        ):
            assert is_reachable("192.168.1.42") is False

    def test_uses_default_port_22(self):
        with patch("kobo.collectors.ssh.network.socket.create_connection") as mock_conn:
            mock_conn.return_value.__enter__ = MagicMock(return_value=MagicMock())
            mock_conn.return_value.__exit__ = MagicMock(return_value=False)
            is_reachable("192.168.1.42")
            mock_conn.assert_called_once_with(("192.168.1.42", 22), timeout=5)

    def test_uses_custom_port(self):
        with patch("kobo.collectors.ssh.network.socket.create_connection") as mock_conn:
            mock_conn.return_value.__enter__ = MagicMock(return_value=MagicMock())
            mock_conn.return_value.__exit__ = MagicMock(return_value=False)
            is_reachable("192.168.1.42", port=2222)
            mock_conn.assert_called_once_with(("192.168.1.42", 2222), timeout=5)


class TestOpenClient:
    def test_returns_ssh_client(self, device):
        with patch("kobo.collectors.ssh.network.paramiko.SSHClient") as mock_cls:
            result = open_client(device)
            assert result is mock_cls.return_value

    def test_sets_auto_add_policy(self, device):
        with (
            patch("kobo.collectors.ssh.network.paramiko.SSHClient") as mock_cls,
            patch("kobo.collectors.ssh.network.paramiko.AutoAddPolicy") as mock_policy,
        ):
            client = mock_cls.return_value
            open_client(device)
            client.set_missing_host_key_policy.assert_called_once_with(
                mock_policy.return_value
            )

    def test_connects_with_correct_params(self, device):
        with patch("kobo.collectors.ssh.network.paramiko.SSHClient") as mock_cls:
            client = mock_cls.return_value
            open_client(device)
            client.connect.assert_called_once_with(
                hostname=device.host,
                username=device.user,
                password=device.password,
                key_filename=device.ssh_key,
                timeout=device.timeout,
                look_for_keys=False,
                allow_agent=False,
            )

    def test_passes_password_auth(self):
        from kobo.config.models import KoboDevice

        device = KoboDevice(name="x", host="10.0.0.1", user="root", password="secret")
        with patch("kobo.collectors.ssh.network.paramiko.SSHClient") as mock_cls:
            client = mock_cls.return_value
            open_client(device)
            _, kwargs = client.connect.call_args
            assert kwargs["password"] == "secret"
            assert kwargs["key_filename"] is None
