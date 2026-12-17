"""Tests for the AXP192 number platform.

The bounds live in Python so `esphome config` can check them, while the scale
lives in the model table. These tests keep the two in step.
"""

from pathlib import Path
import re

from esphome.components.axp192 import number as axp_number

COMPONENT_DIR = Path(__file__).parents[3] / "esphome" / "components" / "axp192"


def _numbers_block() -> str:
    source = (COMPONENT_DIR / "axp192.cpp").read_text()
    return source.split("constexpr AxpNumber NUMBERS[] = {", 1)[1].split("\n};", 1)[0]


def _entry(setting: str) -> str:
    return _numbers_block().split(f'"{setting}"', 1)[1].split('{.name = "', 1)[0]


def test_settings_match_the_cpp_number_table():
    names = re.findall(r'\.name = "([^"]+)"', _numbers_block())

    assert sorted(names) == sorted(axp_number.SETTINGS)


def test_bounds_and_step_follow_the_model_scale():
    for name, setting in axp_number.SETTINGS.items():
        entry = _entry(name)
        offset = int(re.search(r"\.offset = (-?\d+)", entry).group(1))
        step = int(re.search(r"\.step = (\d+)", entry).group(1))
        min_code = int(re.search(r"\.min_code = (\d+)", entry).group(1))
        max_code = int(re.search(r"\.max_code = (\d+)", entry).group(1))

        assert setting.step == step, name
        assert setting.min_value == offset + step * min_code, name
        assert setting.max_value == offset + step * max_code, name


def test_every_setting_can_be_configured():
    config = axp_number.CONFIG_SCHEMA(
        {"axp_id": "pmu", **{name: {"name": name} for name in axp_number.SETTINGS}}
    )

    assert set(config) >= set(axp_number.SETTINGS)
