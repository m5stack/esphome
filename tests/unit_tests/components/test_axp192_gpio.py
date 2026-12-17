"""Tests for the AXP192 GPIO expander pin schema."""

import pytest

from esphome.components.axp192 import GPIO_PIN_COUNT, _validate_modes, _validate_pin
import esphome.config_validation as cv


def _pin(**kwargs) -> dict:
    return {"axp192": "pmu", **kwargs}


def test_the_expander_offers_gpio0_to_gpio4():
    assert GPIO_PIN_COUNT == 5


def test_a_pin_accepts_the_pins_the_chip_has():
    from esphome.components.axp192 import AXP192_PIN_SCHEMA

    for number in range(GPIO_PIN_COUNT):
        config = AXP192_PIN_SCHEMA(_pin(number=number, mode={"input": True}))
        assert config["number"] == number


def test_a_pin_rejects_a_number_the_chip_does_not_have():
    from esphome.components.axp192 import AXP192_PIN_SCHEMA

    with pytest.raises(cv.Invalid, match="must be at most 4"):
        AXP192_PIN_SCHEMA(_pin(number=5, mode={"input": True}))


def test_a_pin_needs_a_mode():
    # There is no sensible default: a pin that is neither input nor output would
    # leave the chip in whatever function it powered up in.
    with pytest.raises(cv.Invalid, match="Mode must be either input or output"):
        (_validate_modes({"input": False, "output": False}),)


def test_input_and_output_together_are_rejected():
    with pytest.raises(cv.Invalid, match="Mode must be either input or output"):
        _validate_modes({"input": True, "output": True})


def test_a_pullup_is_not_offered():
    """The chip has pull-downs only, so a pull-up would be a lie."""
    from esphome.components.axp192 import AXP192_PIN_SCHEMA

    with pytest.raises(cv.Invalid, match="extra keys not allowed"):
        AXP192_PIN_SCHEMA(_pin(number=1, mode={"input": True, "pullup": True}))


def test_a_pulldown_needs_an_input():
    with pytest.raises(cv.Invalid, match="only available on an input"):
        _validate_modes({"input": False, "output": True, "pulldown": True})


@pytest.mark.parametrize("number", [0, 1, 2])
def test_the_first_three_pins_have_a_pulldown(number):
    _validate_pin({"number": number, "mode": {"input": True, "pulldown": True}}, {})


@pytest.mark.parametrize("number", [3, 4])
def test_gpio3_and_gpio4_have_no_pulldown(number):
    with pytest.raises(cv.Invalid, match="only wired for GPIO0, GPIO1 and GPIO2"):
        _validate_pin({"number": number, "mode": {"input": True, "pulldown": True}}, {})
