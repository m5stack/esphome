import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv
from esphome.const import CONF_DIRECTION
from esphome.types import ConfigType

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["i2c"]
DOMAIN = "m5stack_unit_scroll"
MULTI_CONF = True

CONF_M5STACK_UNIT_SCROLL_ID = "m5stack_unit_scroll_id"
CONF_RGB_RED = "rgb_red"
CONF_RGB_GREEN = "rgb_green"
CONF_RGB_BLUE = "rgb_blue"

m5stack_unit_scroll_ns = cg.esphome_ns.namespace("m5stack_unit_scroll")
M5StackUnitScroll = m5stack_unit_scroll_ns.class_(
    "M5StackUnitScroll", i2c.I2CDevice, cg.Component
)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(M5StackUnitScroll),
        cv.Optional(CONF_DIRECTION, default=False): cv.boolean,
        cv.Optional(CONF_RGB_RED, default=0): cv.int_range(min=0, max=255),
        cv.Optional(CONF_RGB_GREEN, default=255): cv.int_range(min=0, max=255),
        cv.Optional(CONF_RGB_BLUE, default=0): cv.int_range(min=0, max=255),
    }
).extend(i2c.i2c_device_schema(0x40))


async def to_code(config: ConfigType) -> None:
    var = await i2c.new_i2c_component(config)
    cg.add(var.set_initial_direction(config[CONF_DIRECTION]))
    cg.add(
        var.set_initial_rgb_color(
            config[CONF_RGB_RED], config[CONF_RGB_GREEN], config[CONF_RGB_BLUE]
        )
    )
