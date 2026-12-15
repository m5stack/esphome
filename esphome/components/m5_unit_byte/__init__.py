from collections.abc import Callable

import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv
from esphome.const import CONF_BLUE, CONF_GREEN, CONF_MODEL, CONF_PLATFORM, CONF_RED
import esphome.final_validate as fv
from esphome.types import ID, ConfigType

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["i2c"]
DOMAIN = "m5_unit_byte"
MULTI_CONF = True

CONF_M5_UNIT_BYTE_ID = "m5_unit_byte_id"
CONF_ON_COLOR = "on_color"
CONF_OFF_COLOR = "off_color"

MODEL_BYTESWITCH = "byteswitch"
MODEL_BYTEBUTTON = "bytebutton"

CHANNEL_COUNT = 8

m5_unit_byte_ns = cg.esphome_ns.namespace("m5_unit_byte")
M5UnitByte = m5_unit_byte_ns.class_("M5UnitByte", i2c.I2CDevice, cg.Component)

COLOR_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_RED, default="0%"): cv.percentage,
        cv.Optional(CONF_GREEN, default="0%"): cv.percentage,
        cv.Optional(CONF_BLUE, default="0%"): cv.percentage,
    }
)

# With on_color or off_color set, the unit lights each channel's LED by itself from the channel's state
BASE_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(M5UnitByte),
        cv.Optional(CONF_ON_COLOR): COLOR_SCHEMA,
        cv.Optional(CONF_OFF_COLOR): COLOR_SCHEMA,
    }
).extend(cv.COMPONENT_SCHEMA)

# Both units run the same firmware. They differ in the default address, and a ByteButton's status bit is 0 while
# its button is pressed, where a ByteSwitch's bit is 1 while its switch is on.
CONFIG_SCHEMA = cv.typed_schema(
    {
        MODEL_BYTESWITCH: BASE_SCHEMA.extend(i2c.i2c_device_schema(0x46)),
        MODEL_BYTEBUTTON: BASE_SCHEMA.extend(i2c.i2c_device_schema(0x47)),
    },
    key=CONF_MODEL,
    lower=True,
)


def uses_automatic_leds(config: ConfigType) -> bool:
    return CONF_ON_COLOR in config or CONF_OFF_COLOR in config


def _rgb(color: ConfigType | None) -> int:
    if color is None:
        return 0
    red, green, blue = (
        round(color[key] * 255) for key in (CONF_RED, CONF_GREEN, CONF_BLUE)
    )
    return (red << 16) | (green << 8) | blue


async def to_code(config: ConfigType) -> None:
    var = await i2c.new_i2c_component(config, config[CONF_MODEL] == MODEL_BYTEBUTTON)
    if uses_automatic_leds(config):
        cg.add(
            var.set_automatic_colors(
                _rgb(config.get(CONF_ON_COLOR)), _rgb(config.get(CONF_OFF_COLOR))
            )
        )


def validate_unique(domain: str, key: str) -> Callable[[ConfigType], None]:
    """Final validation that no other m5_unit_byte entry of the domain on the same hub has the same key value."""

    def validator(config: ConfigType) -> None:
        hub_id: ID = config[CONF_M5_UNIT_BYTE_ID]
        # The entry itself is in the full config too, so a clash means a second match
        matches = sum(
            other.get(CONF_PLATFORM) == DOMAIN
            and other[CONF_M5_UNIT_BYTE_ID] == hub_id
            and other[key] == config[key]
            for other in fv.full_config.get().get(domain, [])
        )
        if matches > 1:
            raise cv.Invalid(
                f"Another {domain} already uses {key} {config[key]} of '{hub_id}'",
                path=[key],
            )

    return validator
