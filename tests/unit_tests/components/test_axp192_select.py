"""Tests for the AXP192 select platform.

The option labels live in Python because the select entity needs them at config
time, while the values live in the model table. These tests keep the two in step.
"""

from pathlib import Path
import re

import pytest

from esphome.components.axp192 import select as axp_select
import esphome.config_validation as cv

COMPONENT_DIR = Path(__file__).parents[3] / "esphome" / "components" / "axp192"

#: Label suffix -> the factor the model table stores values in. `ms` must come
#: before `s` and `min` before either, or `128ms` would parse as 128 seconds.
UNITS = {
    "ms": 1,
    "min": 1,
    "mA": 1,
    "uA": 1,
    "s": 1000,
    "h": 1,
    "%": 1,
    "V": 1000,
    "none": 1,
}


def _selects_block() -> str:
    source = (COMPONENT_DIR / "axp192.cpp").read_text()
    return source.split("constexpr AxpSelect SELECTS[] = {", 1)[1].split("\n};", 1)[0]


def _tables() -> dict[str, list[int]]:
    """Values of every value table, in the order the select presents them."""
    source = (COMPONENT_DIR / "axp192.cpp").read_text()
    tables: dict[str, list[int]] = {}
    for name in re.findall(
        r"constexpr AxpLutEntry (\w+)\[\] = \{(.*?)\n\};", source, re.DOTALL
    ):
        tables[name[0]] = [int(value) for value in re.findall(r"\{(\d+),", name[1])]
    return tables


def _table_for(setting: str) -> list[int]:
    block = _selects_block()
    entry = block.split(f'"{setting}"', 1)[1]
    table = re.search(r"\.entries = (\w+)", entry).group(1)
    return _tables()[table]


def _parse_label(setting: str, label: str) -> int:
    """The value a label stands for, in the unit the model table stores."""
    if label in axp_select.UNLABELLED_VALUES.get(setting, {}):
        return axp_select.UNLABELLED_VALUES[setting][label]
    match = re.match(r"^([\d.]+)(ms|min|mA|uA|s|h|%|V)$", label)
    assert match, f"label {label!r} needs a unit"
    return round(float(match.group(1)) * UNITS[match.group(2)])


def test_settings_match_the_cpp_select_table():
    names = re.findall(r'\.name = "([^"]+)"', _selects_block())

    assert names == list(axp_select.SETTINGS)


@pytest.mark.parametrize("setting", list(axp_select.SETTINGS))
def test_options_match_the_value_table(setting):
    """Option i must be value i, otherwise a select applies the neighbour's value."""
    expected = [_parse_label(setting, label) for label in axp_select.SETTINGS[setting]]

    assert expected == _table_for(setting)


def test_every_setting_can_be_configured():
    config = axp_select.CONFIG_SCHEMA(
        {"axp_id": "pmu", **{name: {"name": name} for name in axp_select.SETTINGS}}
    )

    assert set(config) >= set(axp_select.SETTINGS)


def test_an_unknown_setting_is_rejected():
    with pytest.raises(cv.Invalid, match="extra keys not allowed"):
        axp_select.CONFIG_SCHEMA({"axp_id": "pmu", "vbus_current": {"name": "Nope"}})


def test_a_setting_is_optional():
    assert "charge_current" not in axp_select.CONFIG_SCHEMA({"axp_id": "pmu"})


def test_initial_option_accepts_a_label_from_the_setting():
    config = axp_select.CONFIG_SCHEMA(
        {
            "axp_id": "pmu",
            "charge_voltage": {
                "name": "Charge Voltage",
                "initial_option": "4.2V",
            },
        }
    )

    assert config["charge_voltage"]["initial_option"] == "4.2V"


def test_initial_option_rejects_a_label_of_another_setting():
    """A label must belong to its own setting, not just to any table."""
    with pytest.raises(cv.Invalid, match="is not one of"):
        axp_select.CONFIG_SCHEMA(
            {
                "axp_id": "pmu",
                "charge_voltage": {
                    "name": "Charge Voltage",
                    "initial_option": "780mA",
                },
            }
        )


def test_initial_option_is_absent_by_default():
    config = axp_select.CONFIG_SCHEMA(
        {"axp_id": "pmu", "charge_voltage": {"name": "Charge Voltage"}}
    )

    assert "initial_option" not in config["charge_voltage"]
