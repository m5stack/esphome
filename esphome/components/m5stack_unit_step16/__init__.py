import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv
from esphome.types import ConfigType

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["i2c"]
DOMAIN = "m5stack_unit_step16"
MULTI_CONF = True

CONF_M5STACK_UNIT_STEP16_ID = "m5stack_unit_step16_id"
CONF_LED_BRIGHTNESS = "led_brightness"
CONF_LED_ENABLED = "led_enabled"
CONF_RGB_BRIGHTNESS = "rgb_brightness"
CONF_RGB_ENABLED = "rgb_enabled"
CONF_RGB_RED = "rgb_red"
CONF_RGB_GREEN = "rgb_green"
CONF_RGB_BLUE = "rgb_blue"

m5stack_unit_step16_ns = cg.esphome_ns.namespace("m5stack_unit_step16")
M5StackUnitStep16 = m5stack_unit_step16_ns.class_(
    "M5StackUnitStep16", i2c.I2CDevice, cg.Component
)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(M5StackUnitStep16),
        cv.Optional(CONF_LED_BRIGHTNESS, default=50): cv.int_range(min=0, max=100),
        cv.Optional(CONF_LED_ENABLED, default=True): cv.boolean,
        cv.Optional(CONF_RGB_BRIGHTNESS, default=50): cv.int_range(min=0, max=100),
        cv.Optional(CONF_RGB_ENABLED, default=True): cv.boolean,
        cv.Optional(CONF_RGB_RED, default=0): cv.int_range(min=0, max=255),
        cv.Optional(CONF_RGB_GREEN, default=255): cv.int_range(min=0, max=255),
        cv.Optional(CONF_RGB_BLUE, default=0): cv.int_range(min=0, max=255),
    }
).extend(i2c.i2c_device_schema(0x48))


async def to_code(config: ConfigType) -> None:
    var = await i2c.new_i2c_component(config)
    cg.add(var.set_initial_led_brightness(config[CONF_LED_BRIGHTNESS]))
    cg.add(var.set_initial_led_enabled(config[CONF_LED_ENABLED]))
    cg.add(var.set_initial_rgb_brightness(config[CONF_RGB_BRIGHTNESS]))
    cg.add(var.set_initial_rgb_enabled(config[CONF_RGB_ENABLED]))
    cg.add(
        var.set_initial_rgb_color(
            config[CONF_RGB_RED], config[CONF_RGB_GREEN], config[CONF_RGB_BLUE]
        )
    )
