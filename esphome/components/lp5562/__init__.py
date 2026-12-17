import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv
from esphome.const import CONF_POWER_SAVE_MODE
from esphome.types import ConfigType

CODEOWNERS = ["@DennisGaida", "@m5stack"]
DEPENDENCIES = ["i2c"]
DOMAIN = "lp5562"
MULTI_CONF = True

CONF_LOGARITHMIC_DIMMING = "logarithmic_dimming"
CONF_USE_INTERNAL_CLK = "use_internal_clk"
CONF_HIGH_PWM_FREQ = "high_pwm_freq"
CONF_RED_CURRENT = "red_current"
CONF_GREEN_CURRENT = "green_current"
CONF_BLUE_CURRENT = "blue_current"
CONF_WHITE_CURRENT = "white_current"

lp5562_ns = cg.esphome_ns.namespace("lp5562")
LP5562Output = lp5562_ns.class_("LP5562Output", cg.Component, i2c.I2CDevice)

CONFIG_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(LP5562Output),
            cv.Optional(CONF_LOGARITHMIC_DIMMING, default=False): cv.boolean,
            cv.Optional(CONF_USE_INTERNAL_CLK, default=True): cv.boolean,
            cv.Optional(CONF_POWER_SAVE_MODE, default=False): cv.boolean,
            cv.Optional(CONF_HIGH_PWM_FREQ, default=False): cv.boolean,
            cv.Optional(CONF_RED_CURRENT): cv.float_range(min=0.0, max=25.5),
            cv.Optional(CONF_GREEN_CURRENT): cv.float_range(min=0.0, max=25.5),
            cv.Optional(CONF_BLUE_CURRENT): cv.float_range(min=0.0, max=25.5),
            cv.Optional(CONF_WHITE_CURRENT): cv.float_range(min=0.0, max=25.5),
        }
    )
    .extend(cv.COMPONENT_SCHEMA)
    .extend(i2c.i2c_device_schema(0x30))
)

# Register order in LP5562_REG_CURRENT: blue, green, red, white.
_CHANNEL_CURRENTS = (
    (0, CONF_BLUE_CURRENT),
    (1, CONF_GREEN_CURRENT),
    (2, CONF_RED_CURRENT),
    (3, CONF_WHITE_CURRENT),
)


async def to_code(config: ConfigType) -> None:
    var = await i2c.new_i2c_component(config)
    cg.add(var.set_logarithmic_dimming(config[CONF_LOGARITHMIC_DIMMING]))
    cg.add(var.set_use_internal_clk(config[CONF_USE_INTERNAL_CLK]))
    cg.add(var.set_power_save_mode(config[CONF_POWER_SAVE_MODE]))
    cg.add(var.set_high_pwm_freq(config[CONF_HIGH_PWM_FREQ]))
    for channel, key in _CHANNEL_CURRENTS:
        if (current := config.get(key)) is not None:
            cg.add(var.set_channel_current(channel, round(current * 10)))
