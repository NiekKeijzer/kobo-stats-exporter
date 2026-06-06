import pathlib

import pytest
from pytest import MonkeyPatch

from kobo.config.factory import resolve_value, config_factory
from kobo.config.models import Config, MQTTConfig


class TestResolveValue:
    def test_returns_default_when_env_not_set(self, monkeypatch: MonkeyPatch) -> None:
        monkeypatch.delenv("MY_KEY", raising=False)
        monkeypatch.delenv("MY_KEY_FILE", raising=False)
        assert resolve_value("my_key", default="fallback") == "fallback"

    def test_returns_none_when_no_default_and_env_not_set(
        self, monkeypatch: MonkeyPatch
    ) -> None:
        monkeypatch.delenv("MY_KEY", raising=False)
        monkeypatch.delenv("MY_KEY_FILE", raising=False)
        assert resolve_value("my_key") is None

    def test_returns_env_var_value(self, monkeypatch: MonkeyPatch) -> None:
        monkeypatch.setenv("MY_KEY", "from_env")
        monkeypatch.delenv("MY_KEY_FILE", raising=False)
        assert resolve_value("my_key") == "from_env"

    def test_key_is_uppercased(self, monkeypatch: MonkeyPatch) -> None:
        monkeypatch.setenv("MY_KEY", "upper")
        monkeypatch.delenv("MY_KEY_FILE", raising=False)
        assert resolve_value("MY_KEY") == "upper"

    def test_reads_value_from_file(
        self, monkeypatch: MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        secret = tmp_path / "secret.txt"
        secret.write_text("file_value")
        monkeypatch.setenv("MY_KEY_FILE", str(secret))
        assert resolve_value("my_key") == "file_value"

    def test_file_value_is_stripped(
        self, monkeypatch: MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        secret = tmp_path / "secret.txt"
        secret.write_text("  value\n  ")
        monkeypatch.setenv("MY_KEY_FILE", str(secret))
        assert resolve_value("my_key") == "value"

    def test_file_takes_precedence_over_direct_env(
        self, monkeypatch: MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        secret = tmp_path / "secret.txt"
        secret.write_text("from_file")
        monkeypatch.setenv("MY_KEY_FILE", str(secret))
        monkeypatch.setenv("MY_KEY", "from_env")
        assert resolve_value("my_key") == "from_file"

    def test_raises_runtime_error_when_file_missing(
        self, monkeypatch: MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        monkeypatch.setenv("MY_KEY_FILE", str(tmp_path / "nonexistent.txt"))
        with pytest.raises(RuntimeError, match="Failed to read value for MY_KEY"):
            resolve_value("my_key")

    def test_runtime_error_chained_from_os_error(
        self, monkeypatch: MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        monkeypatch.setenv("MY_KEY_FILE", str(tmp_path / "nonexistent.txt"))
        with pytest.raises(RuntimeError) as exc_info:
            resolve_value("my_key")
        assert isinstance(exc_info.value.__cause__, OSError)


class TestConfigFactory:
    def test_creates_flat_config_with_defaults(self, monkeypatch: MonkeyPatch) -> None:
        monkeypatch.setenv("HOST", "mqtt.local")
        for key in ("PORT", "USERNAME", "PASSWORD", "DISCOVERY_PREFIX"):
            monkeypatch.delenv(key, raising=False)

        result = config_factory(MQTTConfig)

        assert result.host == "mqtt.local"
        assert result.port == 1883
        assert result.username == ""
        assert result.password == ""
        assert result.discovery_prefix == "homeassistant"

    def test_flat_config_env_overrides_default(self, monkeypatch: MonkeyPatch) -> None:
        monkeypatch.setenv("HOST", "broker.example.com")
        monkeypatch.setenv("PORT", "8883")
        monkeypatch.setenv("USERNAME", "user")
        monkeypatch.setenv("PASSWORD", "secret")
        monkeypatch.delenv("DISCOVERY_PREFIX", raising=False)

        result = config_factory(MQTTConfig)

        assert result.host == "broker.example.com"
        assert result.port == "8883"
        assert result.username == "user"
        assert result.password == "secret"

    def test_prefix_is_prepended_to_field_names(self, monkeypatch: MonkeyPatch) -> None:
        monkeypatch.setenv("MQTT__HOST", "prefixed.host")
        for key in (
            "MQTT__PORT",
            "MQTT__USERNAME",
            "MQTT__PASSWORD",
            "MQTT__DISCOVERY_PREFIX",
        ):
            monkeypatch.delenv(key, raising=False)

        result = config_factory(MQTTConfig, prefix="mqtt__")

        assert result.host == "prefixed.host"

    def test_creates_nested_config(self, monkeypatch: MonkeyPatch) -> None:
        for key in (
            "KOBO_DEVICE__ID",
            "KOBO_DEVICE__NAME",
            "KOBO_DEVICE__HOST",
            "KOBO_DEVICE__USER",
            "KOBO_DEVICE__SSH_KEY",
            "KOBO_DEVICE__REMOTE_DB_PATH",
            "KOBO_DEVICE__SSH_TIMEOUT",
            "MQTT__HOST",
            "MQTT__PORT",
            "MQTT__USERNAME",
            "MQTT__PASSWORD",
            "MQTT__DISCOVERY_PREFIX",
            "SNAPSHOT_PATH",
        ):
            monkeypatch.delenv(key, raising=False)

        monkeypatch.setenv("KOBO_DEVICE__ID", "clara2e")
        monkeypatch.setenv("KOBO_DEVICE__NAME", "Kobo Clara 2E")
        monkeypatch.setenv("KOBO_DEVICE__HOST", "192.168.1.42")
        monkeypatch.setenv("KOBO_DEVICE__USER", "root")
        monkeypatch.setenv("KOBO_DEVICE__SSH_KEY", "/home/user/.ssh/id_ed25519")
        monkeypatch.setenv("MQTT__HOST", "mqtt.local")

        result = config_factory(Config)

        assert result.kobo_device.id == "clara2e"
        assert result.kobo_device.name == "Kobo Clara 2E"
        assert result.kobo_device.host == "192.168.1.42"
        assert result.mqtt.host == "mqtt.local"

    def test_nested_config_uses_field_defaults(self, monkeypatch: MonkeyPatch) -> None:
        for key in (
            "KOBO_DEVICE__ID",
            "KOBO_DEVICE__NAME",
            "KOBO_DEVICE__HOST",
            "KOBO_DEVICE__USER",
            "KOBO_DEVICE__SSH_KEY",
            "KOBO_DEVICE__REMOTE_DB_PATH",
            "KOBO_DEVICE__SSH_TIMEOUT",
            "MQTT__HOST",
            "MQTT__PORT",
            "MQTT__USERNAME",
            "MQTT__PASSWORD",
            "MQTT__DISCOVERY_PREFIX",
            "SNAPSHOT_PATH",
        ):
            monkeypatch.delenv(key, raising=False)

        monkeypatch.setenv("KOBO_DEVICE__ID", "x")
        monkeypatch.setenv("KOBO_DEVICE__NAME", "x")
        monkeypatch.setenv("KOBO_DEVICE__HOST", "x")
        monkeypatch.setenv("KOBO_DEVICE__USER", "x")
        monkeypatch.setenv("KOBO_DEVICE__SSH_KEY", "x")
        monkeypatch.setenv("MQTT__HOST", "x")

        result = config_factory(Config)

        assert result.kobo_device.ssh_timeout == 10
        assert result.mqtt.port == 1883
        assert result.mqtt.discovery_prefix == "homeassistant"
