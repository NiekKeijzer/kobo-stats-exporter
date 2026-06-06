from typing import Any

import pytest

from kobo.config.models import KoboDevice, MQTTConfig, Config
from kobo.config.constants import REMOTE_DB_PATH, SNAPSHOT_PATH
from kobo.data import BookProgress, FinishedBook, Stats


def make_device(**kwargs: Any) -> KoboDevice:
    defaults: dict[str, Any] = dict(
        id="clara2e",
        name="Kobo Clara 2E",
        host="192.168.1.42",
        user="root",
        ssh_key="/home/user/.ssh/id_ed25519",
    )
    return KoboDevice(**{**defaults, **kwargs})


class TestKoboDevice:
    def test_state_topic(self) -> None:
        device = make_device(id="mykobo")
        assert device.state_topic == "kobo/mykobo/state"

    def test_online_topic(self) -> None:
        device = make_device(id="mykobo")
        assert device.online_topic == "kobo/mykobo/online"

    def test_default_remote_db_path(self) -> None:
        device = make_device()
        assert device.remote_db_path == REMOTE_DB_PATH

    def test_default_ssh_timeout(self) -> None:
        device = make_device()
        assert device.ssh_timeout == 10

    def test_custom_remote_db_path(self) -> None:
        device = make_device(remote_db_path="/custom/path.sqlite")
        assert device.remote_db_path == "/custom/path.sqlite"

    def test_is_frozen(self) -> None:
        device = make_device()
        with pytest.raises((AttributeError, TypeError)):
            device.id = "other"  # type: ignore


class TestMQTTConfig:
    def test_defaults(self) -> None:
        cfg = MQTTConfig(host="mqtt.local")
        assert cfg.port == 1883
        assert cfg.username == ""
        assert cfg.password == ""
        assert cfg.discovery_prefix == "homeassistant"

    def test_is_frozen(self) -> None:
        cfg = MQTTConfig(host="mqtt.local")
        with pytest.raises((AttributeError, TypeError)):
            cfg.host = "other"  # type: ignore


class TestConfig:
    def test_default_snapshot_path(self) -> None:
        device = make_device()
        mqtt = MQTTConfig(host="mqtt.local")
        cfg = Config(kobo_device=device, mqtt=mqtt)
        assert cfg.snapshot_path == SNAPSHOT_PATH

    def test_is_frozen(self) -> None:
        cfg = Config(kobo_device=make_device(), mqtt=MQTTConfig(host="x"))
        with pytest.raises((AttributeError, TypeError)):
            cfg.snapshot_path = "/other"  # type: ignore


class TestBookProgress:
    def test_construction(self) -> None:
        bp = BookProgress(title="Dune", percent=42.5, num_pages=412, pages_read=175)
        assert bp.title == "Dune"
        assert bp.percent == 42.5
        assert bp.num_pages == 412
        assert bp.pages_read == 175


class TestFinishedBook:
    def test_construction(self) -> None:
        fb = FinishedBook(
            title="Dune", author="Herbert", finished="2024-01-15 10:00:00"
        )
        assert fb.title == "Dune"
        assert fb.author == "Herbert"
        assert fb.finished == "2024-01-15 10:00:00"


class TestStats:
    def test_defaults(self) -> None:
        stats = Stats()
        assert stats.current_book == "Unknown"
        assert stats.current_author == ""
        assert stats.current_percent == 0.0
        assert stats.current_pages_total == 0
        assert stats.current_pages_read == 0
        assert stats.minutes_read_today == 0.0
        assert stats.minutes_read_yesterday == 0.0
        assert stats.books_touched_today == 0
        assert stats.book_progress == {}
        assert stats.recently_finished == []
        assert stats.pages_read_today == 0

    def test_book_progress_is_independent_per_instance(self) -> None:
        s1 = Stats()
        s2 = Stats()
        s1.book_progress["x"] = BookProgress("x", 1.0, 100, 1)
        assert "x" not in s2.book_progress

    def test_recently_finished_is_independent_per_instance(self) -> None:
        s1 = Stats()
        s2 = Stats()
        s1.recently_finished.append(FinishedBook("x", "y", "z"))
        assert len(s2.recently_finished) == 0
