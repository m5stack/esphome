"""Tests for the AXP192 sensor platform schema."""

import pytest

from esphome.components.axp192 import sensor as axp_sensor
import esphome.config_validation as cv


def test_battery_level_sensor_is_accepted():
    config = axp_sensor.CONFIG_SCHEMA(
        {"axp_id": "pmu", "battery_level": {"name": "Battery Level"}}
    )

    assert config["battery_level"]["name"] == "Battery Level"
    assert config["battery_level"]["unit_of_measurement"] == "%"
    assert config["battery_level"]["device_class"] == "battery"
    assert config["battery_level"]["state_class"] == "measurement"


def test_battery_level_rejects_the_old_calibration_keys():
    with pytest.raises(cv.Invalid, match="extra keys not allowed"):
        axp_sensor.CONFIG_SCHEMA(
            {
                "axp_id": "pmu",
                "battery_level": {"name": "Battery Level"},
                "battery_discharge_0pc_voltage": 3000,
            }
        )
