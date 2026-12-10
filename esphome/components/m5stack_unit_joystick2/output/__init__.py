import esphome.codegen as cg
from esphome.components import output
import esphome.config_validation as cv
from esphome.const import CONF_CHANNEL, CONF_ID
from esphome.types import ConfigType

from .. import (
    CONF_M5STACK_UNIT_JOYSTICK2_ID,
    M5StackUnitJoystick2,
    m5stack_unit_joystick2_ns,
)

DEPENDENCIES = ["m5stack_unit_joystick2"]

M5StackUnitJoystick2Output = m5stack_unit_joystick2_ns.class_(
    "M5StackUnitJoystick2Output", output.FloatOutput
)
RGBChannel = m5stack_unit_joystick2_ns.enum("RGBChannel", is_class=True)

CHANNELS = {
    "CHANNEL_R": RGBChannel.CHANNEL_R,
    "CHANNEL_G": RGBChannel.CHANNEL_G,
    "CHANNEL_B": RGBChannel.CHANNEL_B,
}

CONFIG_SCHEMA = output.FLOAT_OUTPUT_SCHEMA.extend(
    {
        cv.GenerateID(): cv.declare_id(M5StackUnitJoystick2Output),
        cv.GenerateID(CONF_M5STACK_UNIT_JOYSTICK2_ID): cv.use_id(M5StackUnitJoystick2),
        cv.Required(CONF_CHANNEL): cv.enum(CHANNELS, upper=True),
    }
)


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_ID])
    await output.register_output(var, config)
    await cg.register_parented(var, config[CONF_M5STACK_UNIT_JOYSTICK2_ID])
    cg.add(var.set_channel(config[CONF_CHANNEL]))
