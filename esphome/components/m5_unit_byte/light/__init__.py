import esphome.codegen as cg
from esphome.components import light
import esphome.config_validation as cv
from esphome.const import CONF_LED, CONF_OUTPUT_ID
import esphome.final_validate as fv
from esphome.types import ConfigType

from .. import (
    CHANNEL_COUNT,
    CONF_M5_UNIT_BYTE_ID,
    M5UnitByte,
    m5_unit_byte_ns,
    uses_automatic_leds,
    validate_unique,
)

DEPENDENCIES = ["m5_unit_byte"]

CONF_INDICATOR = "indicator"
# The indicator LED follows the LEDs by the channels
INDICATOR_LED = CHANNEL_COUNT

M5UnitByteLight = m5_unit_byte_ns.class_(
    "M5UnitByteLight", light.LightOutput, cg.Parented.template(M5UnitByte)
)


def validate_led(value: object) -> int:
    if isinstance(value, str) and value.lower() == CONF_INDICATOR:
        return INDICATOR_LED
    return cv.int_range(min=0, max=CHANNEL_COUNT - 1)(value)


CONFIG_SCHEMA = light.RGB_LIGHT_SCHEMA.extend(
    {
        cv.GenerateID(CONF_OUTPUT_ID): cv.declare_id(M5UnitByteLight),
        cv.GenerateID(CONF_M5_UNIT_BYTE_ID): cv.use_id(M5UnitByte),
        cv.Required(CONF_LED): validate_led,
    }
)


def _final_validate(config: ConfigType) -> None:
    validate_unique("light", CONF_LED)(config)
    hub = fv.get_declaring_config(config[CONF_M5_UNIT_BYTE_ID])
    if config[CONF_LED] != INDICATOR_LED and uses_automatic_leds(hub):
        raise cv.Invalid(
            "The unit lights the LEDs by the channels itself while 'on_color' or 'off_color' is set; "
            "remove those, or use only the indicator LED",
            path=[CONF_LED],
        )


FINAL_VALIDATE_SCHEMA = _final_validate


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_OUTPUT_ID], config[CONF_LED])
    await light.register_light(var, config)
    await cg.register_parented(var, config[CONF_M5_UNIT_BYTE_ID])
    if config[CONF_LED] != INDICATOR_LED:
        hub = await cg.get_variable(config[CONF_M5_UNIT_BYTE_ID])
        cg.add(hub.set_host_leds())
