import pathlib
import argparse
import logging

from kobo.config import Config, config_factory
from kobo.collectors.ssh import collect_db
from kobo.collectors.ssh.exceptions import SSHCollectorError
from kobo.collectors.exceptions import DeviceUnreachableError

logger = logging.getLogger(__name__)


def make_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="kobo-stats")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable verbose output"
    )
    args: argparse.Namespace = parser.parse_args()

    return args


def cli() -> None:
    args = make_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    config = config_factory(Config)

    logger.info(f"Starting Kobo stats collection for device {config.kobo_device.host}")

    try:
        db_path = collect_db(
            config.kobo_device, dest=pathlib.Path("./data/kobo.sqlite")
        )
    except DeviceUnreachableError as e:
        logger.error(f"Device unreachable: {e}")
        return
    except SSHCollectorError as e:
        logger.error(f"SSH collection failed: {e}")
        return

    logger.info(f"DB downloaded to {db_path}")


if __name__ == "__main__":
    cli()
