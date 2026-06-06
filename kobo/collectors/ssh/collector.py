import logging
import pathlib
import tempfile
from kobo.config.models import KoboDevice
from kobo.collectors.ssh.network import is_reachable, open_client, download_file
from kobo.collectors.ssh.exceptions import SuspiciousFileSizeError
from kobo.collectors.exceptions import DeviceUnreachableError

logger = logging.getLogger(__name__)


def collect_db(device: KoboDevice, dest: pathlib.Path | None = None) -> pathlib.Path:
    """Download the Kobo SQLite DB via SFTP and return the local path.

    If *dest* is None a temporary file is created; the caller is responsible
    for deleting it when done. Since the program is designed to run in a container
    tmp files should be cleaned up "automatically" after the container stops.
    """
    if not is_reachable(device.host, port=device.port):
        raise DeviceUnreachableError(
            f"{device.host} is not reachable on port {device.port}"
        )

    if dest is None:
        tmp = tempfile.NamedTemporaryFile(
            suffix=".sqlite", prefix="kobo_", delete=False
        )
        dest = pathlib.Path(tmp.name)
        tmp.close()

        logger.debug(f"No destination specified, created temporary file at {dest}")

    with open_client(device) as client:
        logger.debug(f"Connected to {device.host} via SSH, starting download")

        try:
            dest = download_file(
                client, device.remote_db_path, dest, timeout=device.timeout
            )
        except TimeoutError as e:
            raise DeviceUnreachableError(
                f"Download from {device.host} timed out after {device.timeout} seconds"
            ) from e

    # Arbitrary threshold for a valid DB file
    if dest.stat().st_size < 1024:
        raise SuspiciousFileSizeError(
            f"Downloaded DB from {device.host} is suspiciously small: {dest.stat().st_size} bytes"
        )

    return dest
