import dataclasses
import logging
import os
import pathlib
from typing import Final, Type, cast, get_type_hints

from kobo.types import DataclassInstance

SNAPSHOT_PATH: Final[str] = "/data/snapshot.json"
REMOTE_DB_PATH: Final[str] = "/mnt/onboard/.kobo/KoboReader.sqlite"

logger = logging.getLogger(__name__)


def resolve_value[T](key: str, default: T | None = None) -> T | None:
    """
    Resolves a configuration value from the environment, supporting both direct values and file-based values.
    The function first checks if an environment variable with the name `{KEY}_FILE` exists. If it does, it attempts to read the value from the specified file. If the file cannot be read, it raises a RuntimeError. If the `{KEY}_FILE` variable does not exist, it falls back to checking for the direct environment variable `{KEY}` and returns its value or the provided default if it is not set.
    """
    key = key.upper()
    file_path_key = f"{key.upper()}_FILE"

    if file_path_key in os.environ:
        logger.debug(f"Resolving {key} from file specified in {file_path_key}")

        file_path = pathlib.Path(os.environ[file_path_key])

        try:
            logger.debug(f"Resolved value for {key} from file {file_path}")

            return cast(T, file_path.read_text().strip())
        except OSError as e:
            logger.error(f"Failed to read value for {key} from file {file_path}: {e}")

            raise RuntimeError(
                f"Failed to read value for {key} from file {file_path}"
            ) from e

    return cast(T, os.environ.get(key, default))


def config_factory[T: DataclassInstance](config_class: Type[T], prefix: str = "") -> T:
    """
    Factory function to create a configuration instance of the specified class by resolving its fields from the environment.
    The function iterates over the fields of the provided dataclass and uses the `resolve_value` function to obtain the value for each field based on its name. It then constructs an instance of the configuration class using these resolved values.
    """
    field_values = {}
    hints = get_type_hints(config_class)

    for field in dataclasses.fields(config_class):
        field_type = hints[field.name]
        if dataclasses.is_dataclass(field_type):
            logger.debug(
                f"Resolving nested dataclass field {field.name} of type {field_type}"
            )
            field_values[field.name] = config_factory(
                field_type, prefix=f"{prefix}{field.name}__"
            )
            continue

        field_name = field.name
        field_values[field_name] = resolve_value(
            f"{prefix}{field_name}",
            default=field.default if field.default is not dataclasses.MISSING else None,
        )

    return config_class(**field_values)
