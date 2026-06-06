import dataclasses

from kobo.config.constants import REMOTE_DB_PATH, SNAPSHOT_PATH


@dataclasses.dataclass(frozen=True, slots=True)
class KoboDevice:
    name: str
    host: str
    user: str
    password: str | None = None
    ssh_key: str | None = None
    remote_db_path: str = REMOTE_DB_PATH
    port: int = 22
    timeout: int = 10

    def __post_init__(self):
        if not self.password and not self.ssh_key:
            raise ValueError(
                "Either password or ssh_key must be provided for KoboDevice"
            )

        if self.password is not None and self.ssh_key:
            raise ValueError(
                "Only one of password or ssh_key should be provided for KoboDevice"
            )


@dataclasses.dataclass(frozen=True, slots=True)
class MQTTConfig:
    host: str
    port: int = 1883
    username: str = ""
    password: str = ""
    discovery_prefix: str = "homeassistant"


@dataclasses.dataclass(frozen=True, slots=True)
class Config:
    # TODO: support multiple devices
    kobo_device: KoboDevice
    mqtt: MQTTConfig

    snapshot_path: str = SNAPSHOT_PATH
