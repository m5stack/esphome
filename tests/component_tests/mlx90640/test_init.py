"""Tests for mlx90640 configuration validation."""

from typing import Any

import pytest

from esphome.config import validate_config


def _config(refresh_rate: str, frequency: str | None) -> dict[str, Any]:
    i2c: dict[str, Any] = {"sda": 21, "scl": 22}
    if frequency is not None:
        i2c["frequency"] = frequency
    return {
        "esphome": {"name": "thermal"},
        "esp32": {"board": "m5stack-core-esp32", "framework": {"type": "esp-idf"}},
        "i2c": i2c,
        "mlx90640": [{"refresh_rate": refresh_rate}],
    }


@pytest.mark.parametrize(
    ("refresh_rate", "frequency"),
    [
        ("0.5Hz", "25kHz"),
        ("1Hz", None),
        ("2Hz", "100kHz"),
        ("4Hz", "200kHz"),
        ("8Hz", "400kHz"),
    ],
)
def test_bus_fast_enough_for_the_refresh_rate(
    refresh_rate: str, frequency: str | None
) -> None:
    result = validate_config(_config(refresh_rate, frequency), {})
    assert not result.errors, result.errors


@pytest.mark.parametrize(
    ("refresh_rate", "frequency", "needed"),
    [
        ("0.5Hz", "20kHz", "25kHz"),
        ("1Hz", "49kHz", "50kHz"),
        ("2Hz", None, "100kHz"),
        ("4Hz", "100kHz", "200kHz"),
        ("8Hz", "200kHz", "400kHz"),
    ],
)
def test_bus_too_slow_for_the_refresh_rate(
    refresh_rate: str, frequency: str | None, needed: str
) -> None:
    result = validate_config(_config(refresh_rate, frequency), {})
    assert len(result.errors) == 1
    error = result.errors[0]
    assert f"At a refresh rate of {refresh_rate}" in str(error)
    assert f"must run at {needed} or faster" in str(error)
    assert error.path == ["mlx90640", 0, "refresh_rate"]
