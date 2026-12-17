"""Tests for the AW9523B pin conflicts and interrupt pin schema."""

from __future__ import annotations

import pytest

from esphome.components.aw9523b import (
    CONF_AW9523B_ID,
    CONFIG_SCHEMA,
    FINAL_VALIDATE_SCHEMA,
)
from esphome.components.esp32 import KEY_BOARD, KEY_VARIANT, VARIANT_ESP32
from esphome.config import Config
import esphome.config_validation as cv
from esphome.const import (
    CONF_ID,
    CONF_NUMBER,
    CONF_PIN,
    CONF_PLATFORM,
    PlatformFramework,
)
from esphome.core import ID
from esphome.types import ConfigType
from tests.component_tests.types import SetCoreConfigCallable

HUB_ID = "aw9523b_hub"
OTHER_HUB_ID = "aw9523b_hub_2"


def _hub(hub_id: str = HUB_ID) -> ConfigType:
    return {CONF_ID: ID(hub_id, is_declaration=True, type="aw9523b")}


def _hub_ref(hub_id: str | None) -> ID:
    return ID(hub_id, is_declaration=False, type="aw9523b")


def _full_config(
    *domains: tuple[str, ConfigType], hub_ids: tuple[str, ...] = (HUB_ID,)
) -> Config:
    """A full config as the ID pass leaves it, with one entry per `(domain, entry)`."""
    full = Config()
    full["aw9523b"] = [_hub(hub_id) for hub_id in hub_ids]
    for domain, entry in domains:
        full.setdefault(domain, []).append(entry)
    return full


def _gpio_pin(number: int, hub_id: str | None = HUB_ID) -> ConfigType:
    """A binary sensor taking an AW9523B pin, as `esphome config` leaves it.

    An omitted `aw9523b_id` comes back as a nameless ID, which belongs to the only hub there is.
    """
    pin: ConfigType = {CONF_NUMBER: number}
    pin[CONF_AW9523B_ID] = (
        ID(None, is_declaration=False, type="aw9523b")
        if hub_id is None
        else _hub_ref(hub_id)
    )
    return {CONF_PLATFORM: "gpio", CONF_PIN: pin}


def _internal_gpio_pin(number: int) -> ConfigType:
    """A binary sensor on an internal GPIO; its pin carries no `aw9523b_id` at all."""
    return {CONF_PLATFORM: "gpio", CONF_PIN: {CONF_NUMBER: number}}


def _led_output(number: int, hub_id: str | None = HUB_ID) -> ConfigType:
    """An `output: platform: aw9523b` entry, as `esphome config` leaves it."""
    return {
        CONF_PLATFORM: "aw9523b",
        CONF_PIN: number,
        CONF_AW9523B_ID: (
            ID(None, is_declaration=False, type="aw9523b")
            if hub_id is None
            else _hub_ref(hub_id)
        ),
    }


def _stage(set_core_config: SetCoreConfigCallable, full: Config) -> None:
    set_core_config(
        PlatformFramework.ESP32_IDF,
        platform_data={KEY_BOARD: "esp32dev", KEY_VARIANT: VARIANT_ESP32},
        full_config=full,
    )


def test_gpio_pin_rejects_pin_driven_as_output(
    set_core_config: SetCoreConfigCallable,
) -> None:
    _stage(
        set_core_config,
        _full_config(("binary_sensor", _gpio_pin(3)), ("output", _led_output(3))),
    )

    with pytest.raises(cv.Invalid, match="used both as an output"):
        FINAL_VALIDATE_SCHEMA(_hub())


def test_gpio_pin_allowed_when_output_is_on_other_hub(
    set_core_config: SetCoreConfigCallable,
) -> None:
    _stage(
        set_core_config,
        _full_config(
            ("binary_sensor", _gpio_pin(3)),
            ("output", _led_output(3, OTHER_HUB_ID)),
            hub_ids=(HUB_ID, OTHER_HUB_ID),
        ),
    )

    FINAL_VALIDATE_SCHEMA(_hub())
    FINAL_VALIDATE_SCHEMA(_hub(OTHER_HUB_ID))


def test_omitted_hub_id_belongs_to_the_only_hub(
    set_core_config: SetCoreConfigCallable,
) -> None:
    _stage(
        set_core_config,
        _full_config(
            ("binary_sensor", _gpio_pin(11, None)), ("output", _led_output(11, None))
        ),
    )

    with pytest.raises(cv.Invalid, match="used both as an output"):
        FINAL_VALIDATE_SCHEMA(_hub())


def test_two_outputs_on_one_pin_rejected(
    set_core_config: SetCoreConfigCallable,
) -> None:
    _stage(
        set_core_config,
        _full_config(("output", _led_output(5)), ("output", _led_output(5))),
    )

    with pytest.raises(cv.Invalid, match="more than one"):
        FINAL_VALIDATE_SCHEMA(_hub())


def test_distinct_pins_allowed(set_core_config: SetCoreConfigCallable) -> None:
    _stage(
        set_core_config,
        _full_config(("binary_sensor", _gpio_pin(3)), ("output", _led_output(0))),
    )

    FINAL_VALIDATE_SCHEMA(_hub())


def test_internal_gpio_pin_is_not_one_of_ours(
    set_core_config: SetCoreConfigCallable,
) -> None:
    """An internal pin shares the number range, so it must not be read as an AW9523B pin."""
    _stage(
        set_core_config,
        _full_config(
            ("binary_sensor", _internal_gpio_pin(0)), ("output", _led_output(0))
        ),
    )

    FINAL_VALIDATE_SCHEMA(_hub())


def test_interrupt_pin_routes_through_shared_validator(
    set_core_config: SetCoreConfigCallable,
) -> None:
    _stage(set_core_config, _full_config())

    with pytest.raises(cv.Invalid, match="'inverted: true' is not supported"):
        CONFIG_SCHEMA(
            {"id": "aw9523b_hub", "interrupt_pin": {"number": 16, "inverted": True}}
        )
