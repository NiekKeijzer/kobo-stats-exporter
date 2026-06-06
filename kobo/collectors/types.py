import pathlib
from typing import Protocol

from kobo.config.models import KoboDevice


class Collector(Protocol):
    def __call__(
        self, device: KoboDevice, dest: pathlib.Path | None = None
    ) -> pathlib.Path: ...
