import dataclasses

from kobo.config.constants import REMOTE_DB_PATH, SNAPSHOT_PATH


@dataclasses.dataclass(frozen=True, slots=True)
class KoboDevice:
    id: str
    name: str
    host: str
    user: str
    ssh_key: str
    remote_db_path: str = REMOTE_DB_PATH
    ssh_timeout: int = 10

    @property
    def state_topic(self) -> str:
        return f"kobo/{self.id}/state"

    @property
    def online_topic(self) -> str:
        return f"kobo/{self.id}/online"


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
