"""Tests for m5_unit_byte configuration validation."""

from typing import Any

import pytest

from esphome.config import validate_config


def _config(
    hub: dict[str, Any],
    binary_sensors: list[dict[str, Any]] | None = None,
    lights: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    config: dict[str, Any] = {
        "esphome": {"name": "byte"},
        "esp32": {"board": "m5stack-core-esp32", "framework": {"type": "esp-idf"}},
        "i2c": {"sda": 21, "scl": 22},
        "m5_unit_byte": [{"id": "unit", **hub}],
    }
    if binary_sensors:
        config["binary_sensor"] = [
            {"platform": "m5_unit_byte", **entry} for entry in binary_sensors
        ]
    if lights:
        config["light"] = [{"platform": "m5_unit_byte", **entry} for entry in lights]
    return config


@pytest.mark.parametrize(
    ("model", "address"), [("byteswitch", 0x46), ("ByteButton", 0x47)]
)
def test_model_sets_the_default_address(model: str, address: int) -> None:
    result = validate_config(_config({"model": model}), {})
    assert not result.errors, result.errors
    assert result["m5_unit_byte"][0]["address"] == address


def test_model_is_required() -> None:
    result = validate_config(_config({}), {})
    assert len(result.errors) == 1
    assert "model not specified" in str(result.errors[0])


def test_a_channel_takes_one_binary_sensor() -> None:
    result = validate_config(
        _config(
            {"model": "byteswitch"},
            binary_sensors=[
                {"channel": 2, "name": "First"},
                {"channel": 2, "name": "Second"},
            ],
        ),
        {},
    )
    assert result.errors
    assert all("already uses channel 2" in str(error) for error in result.errors)


def test_channels_of_different_units_may_match() -> None:
    config = _config(
        {"model": "byteswitch"},
        binary_sensors=[
            {"m5_unit_byte_id": "unit", "channel": 2, "name": "Switch"},
            {"m5_unit_byte_id": "other", "channel": 2, "name": "Button"},
        ],
    )
    config["m5_unit_byte"].append({"id": "other", "model": "bytebutton"})
    result = validate_config(config, {})
    assert not result.errors, result.errors


@pytest.mark.parametrize("led", [0, 7])
def test_channel_lights_conflict_with_automatic_colors(led: int) -> None:
    result = validate_config(
        _config(
            {"model": "byteswitch", "on_color": {"green": "100%"}},
            lights=[{"led": led, "name": "LED"}],
        ),
        {},
    )
    assert len(result.errors) == 1
    assert "lights the LEDs by the channels itself" in str(result.errors[0])
    assert result.errors[0].path == ["light", 0, "led"]


def test_indicator_light_works_with_automatic_colors() -> None:
    result = validate_config(
        _config(
            {"model": "bytebutton", "off_color": {"blue": "50%"}},
            lights=[{"led": "Indicator", "name": "Indicator"}],
        ),
        {},
    )
    assert not result.errors, result.errors
    assert result["light"][0]["led"] == 8


@pytest.mark.parametrize("led", [-1, 8, "status"])
def test_led_must_be_a_channel_or_the_indicator(led: Any) -> None:
    result = validate_config(
        _config({"model": "byteswitch"}, lights=[{"led": led, "name": "LED"}]), {}
    )
    assert result.errors
