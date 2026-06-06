import pytest

from kobo.config.models import KoboDevice


@pytest.fixture
def device() -> KoboDevice:
    return KoboDevice(
        name="Kobo Libra 2",
        host="192.168.1.42",
        user="root",
        ssh_key="/home/user/.ssh/id_ed25519",
    )
