"""M5Stack 16x16 TM1680 LED matrix display."""

import esphome.codegen as cg
from esphome.components import display, i2c, switch
import esphome.config_validation as cv
from esphome.const import CONF_ID
from esphome.types import ConfigType

from . import m5stack_tm1680_ns

DEPENDENCIES = ["i2c"]
CONF_POWER_SWITCH = "power_switch"

MatrixDisplay = m5stack_tm1680_ns.class_(
    "MatrixDisplay", display.DisplayBuffer, i2c.I2CDevice
)

CONFIG_SCHEMA = (
    display.FULL_DISPLAY_SCHEMA.extend(
        {
            cv.GenerateID(): cv.declare_id(MatrixDisplay),
            cv.Optional(CONF_POWER_SWITCH): cv.use_id(switch.Switch),
        }
    )
    .extend(i2c.i2c_device_schema(None))
    .extend(cv.polling_component_schema("1s"))
)


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_ID])
    if power_switch := config.get(CONF_POWER_SWITCH):
        cg.add(var.set_power_switch(await cg.get_variable(power_switch)))
    await display.register_display(var, config)
    await i2c.register_i2c_device(var, config)
    await display.add_writer(var, config)
