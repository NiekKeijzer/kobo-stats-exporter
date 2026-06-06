import base64
import io
import logging
import secrets
import pathlib
import socket
import paramiko
import shlex
from kobo.config import KoboDevice
from kobo.collectors.ssh.exceptions import DownloadError

logger = logging.getLogger(__name__)


def is_reachable(host: str, port: int = 22) -> bool:
    try:
        with socket.create_connection((host, port), timeout=5):
            return True
    except socket.timeout, ConnectionRefusedError, OSError:
        return False


def open_client(device: KoboDevice) -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        hostname=device.host,
        username=device.user,
        password=device.password,
        key_filename=device.ssh_key,
        timeout=device.timeout,
        look_for_keys=False,
        allow_agent=False,
    )
    return client


def download_file(
    client: paramiko.SSHClient,
    remote_path: str,
    local_path: pathlib.Path,
    timeout: int = 10,
) -> pathlib.Path:
    """
    Kobo does not support SFTP, SCP or rsync, so we have to use a workaround
    by invoking a shell command to output the DB contents and redirecting
    it to a local file. We base64-encode the file contents to ensure safe
    transmission over the shell, and use unique start/end markers to extract
    the relevant output while ignoring shell noise.
    """
    channel = client.invoke_shell()
    channel.settimeout(timeout)

    tag = secrets.token_hex(6)
    start, end = f"S_{tag}", f"E_{tag}"

    channel.send(
        f"echo {shlex.quote(start)}; base64 {shlex.quote(remote_path)}; echo {shlex.quote(end)}\n"
    )

    buf = io.BytesIO()
    end_bytes = end.encode()

    # End marker shows up 3 times because of shell noise (echo + command output + echo)
    while buf.getvalue().count(end_bytes) < 3:
        chunk = channel.recv(65536)
        if not chunk:
            break
        logger.debug(
            f"Received chunk of size {len(chunk)} bytes from {client.get_transport().getpeername()[0]}"
        )
        buf.write(chunk)

    text = buf.getvalue().decode("latin-1")
    if start not in text or end not in text:
        raise DownloadError(
            f"Failed to find expected start/end markers in output from {client.get_transport().getpeername()[0]}"
        )

    b64 = text.split(start)[-1].split(end)[0]
    data = base64.b64decode("".join(b64.split()))
    local_path.write_bytes(data)

    return local_path
