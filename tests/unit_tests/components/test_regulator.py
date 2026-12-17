"""Tests for the regulator platform schemas and shared validation."""

from collections.abc import Iterator

import pytest

from esphome import pins
from esphome.components import regulator
from esphome.components.axp2101 import regulator as axp_regulator
from esphome.components.esp32.const import KEY_BOARD
from esphome.components.gpio import regulator as gpio_regulator
from esphome.config import path_context
import esphome.config_validation as cv
from esphome.const import (
    CONF_ID,
    KEY_CORE,
    KEY_ESP32,
    KEY_TARGET_FRAMEWORK,
    KEY_TARGET_PLATFORM,
    KEY_VARIANT,
    PLATFORM_ESP32,
)
from esphome.core import CORE


@pytest.fixture
def pin_context() -> Iterator[None]:
    """Give the GPIO pin validator the target data it reads."""
    CORE.data[KEY_CORE] = {
        KEY_TARGET_PLATFORM: PLATFORM_ESP32,
        KEY_TARGET_FRAMEWORK: "esp-idf",
    }
    CORE.data[KEY_ESP32] = {KEY_BOARD: "esp32dev", KEY_VARIANT: "ESP32"}
    saved_pins = pins.PIN_SCHEMA_REGISTRY.pins_used
    pins.PIN_SCHEMA_REGISTRY.pins_used = {}
    token = path_context.set(["regulator", 0])
    try:
        yield
    finally:
        path_context.reset(token)
        pins.PIN_SCHEMA_REGISTRY.pins_used = saved_pins


@pytest.mark.parametrize(
    "value, expected",
    [
        ("3300mV", 3300),
        ("3.3V", 3300),
        ("3.3volt", 3300),
        ("1800", 1800),
        (3300, 3300),
    ],
)
def test_voltage_accepts_units_and_bare_millivolts(value, expected):
    assert regulator.voltage_mv(value) == expected


@pytest.mark.parametrize("value", [0, -1, "0V", 3.3, True, "not a voltage"])
def test_voltage_rejects_zero_negative_and_unitless_floats(value):
    with pytest.raises(cv.Invalid):
        regulator.voltage_mv(value)


def _schema():
    return regulator.regulator_schema(regulator.Regulator)


def test_shared_defaults_leave_a_regulator_off_after_boot():
    config = _schema()({})

    assert config[regulator.CONF_BOOT_ON] is False
    assert config[regulator.CONF_ALWAYS_ON] is False
    assert config[regulator.CONF_STARTUP_DELAY].total_milliseconds == 0


def test_always_on_implies_boot_on():
    config = _schema()({regulator.CONF_ALWAYS_ON: True})

    assert config[regulator.CONF_BOOT_ON] is True


def test_voltage_range_must_not_be_inverted():
    with pytest.raises(cv.Invalid, match="must be below"):
        _schema()({regulator.CONF_MIN_VOLTAGE: 3300, regulator.CONF_MAX_VOLTAGE: 2800})


def test_startup_voltage_must_fit_the_configured_range():
    with pytest.raises(cv.Invalid, match="must not be below"):
        _schema()(
            {
                regulator.CONF_VOLTAGE: 1200,
                regulator.CONF_MIN_VOLTAGE: 1800,
            }
        )
    with pytest.raises(cv.Invalid, match="must not be above"):
        _schema()(
            {
                regulator.CONF_VOLTAGE: 3300,
                regulator.CONF_MAX_VOLTAGE: 3000,
            }
        )


def test_gpio_regulator_accepts_a_pin_and_boot_options(pin_context):
    config = gpio_regulator.CONFIG_SCHEMA(
        {
            "pin": "GPIO18",
            regulator.CONF_BOOT_ON: True,
            regulator.CONF_ALWAYS_ON: True,
            regulator.CONF_STARTUP_DELAY: "10ms",
        }
    )

    assert config["pin"]["number"] == 18
    assert config[regulator.CONF_BOOT_ON] is True
    assert config[regulator.CONF_STARTUP_DELAY].total_milliseconds == 10


def test_gpio_regulator_rejects_voltage_keys(pin_context):
    for key, value in (
        (regulator.CONF_VOLTAGE, "3300mV"),
        (regulator.CONF_MIN_VOLTAGE, 1800),
        (regulator.CONF_MAX_VOLTAGE, 3300),
    ):
        with pytest.raises(cv.Invalid, match="not supported by a GPIO regulator"):
            gpio_regulator.CONFIG_SCHEMA({"pin": "GPIO18", key: value})


def test_gpio_regulator_requires_a_pin(pin_context):
    with pytest.raises(cv.Invalid, match="required key not provided @ data\\['pin'\\]"):
        gpio_regulator.CONFIG_SCHEMA({})


def test_axp_entry_defaults_are_copied_into_each_rail():
    config = axp_regulator.CONFIG_SCHEMA(
        {
            regulator.CONF_VOLTAGE: "3300mV",
            regulator.CONF_STARTUP_DELAY: "10ms",
            axp_regulator.CONF_RAILS: [
                {"id": "rail_dcdc1", "rail": "DCDC1"},
                {
                    "id": "rail_aldo1",
                    "rail": "ALDO1",
                    regulator.CONF_VOLTAGE: 1800,
                    regulator.CONF_STARTUP_DELAY: "2ms",
                },
            ],
        }
    )

    first, second = config[axp_regulator.CONF_RAILS]
    assert first[regulator.CONF_VOLTAGE] == 3300
    assert first[regulator.CONF_STARTUP_DELAY].total_milliseconds == 10
    assert second[regulator.CONF_VOLTAGE] == 1800
    assert second[regulator.CONF_STARTUP_DELAY].total_milliseconds == 2


def test_axp_single_rail_dict_is_accepted_and_gets_the_defaults():
    config = axp_regulator.CONFIG_SCHEMA(
        {
            regulator.CONF_VOLTAGE: 3300,
            axp_regulator.CONF_RAILS: {"id": "rail", "rail": "DCDC1"},
        }
    )

    rail = config[axp_regulator.CONF_RAILS][0]
    assert rail[regulator.CONF_VOLTAGE] == 3300


def test_axp_rails_list_is_required():
    with pytest.raises(
        cv.Invalid, match="required key not provided @ data\\['rails'\\]"
    ):
        axp_regulator.CONFIG_SCHEMA({})


def test_axp_rail_name_is_checked_against_the_chip():
    with pytest.raises(cv.Invalid, match="Unknown value 'DCDC9'"):
        axp_regulator.CONFIG_SCHEMA(
            {axp_regulator.CONF_RAILS: [{"id": "rail", "rail": "DCDC9"}]}
        )


def test_axp_rail_name_is_case_insensitive():
    config = axp_regulator.CONFIG_SCHEMA(
        {axp_regulator.CONF_RAILS: [{"id": "rail", "rail": "dcdc1"}]}
    )

    assert config[axp_regulator.CONF_RAILS][0]["rail"] == "DCDC1"


def test_axp_rail_gets_its_own_id():
    config = axp_regulator.CONFIG_SCHEMA(
        {axp_regulator.CONF_RAILS: [{"id": "rail_dcdc1", "rail": "DCDC1"}]}
    )

    assert config[axp_regulator.CONF_RAILS][0][CONF_ID].id == "rail_dcdc1"
