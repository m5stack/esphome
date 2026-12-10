import esphome.codegen as cg
from esphome.components import output
import esphome.config_validation as cv
from esphome.const import CONF_CHANNEL, CONF_ID
from esphome.types import ConfigType

from .. import CONF_M5STACK_UNIT_SCROLL_ID, M5StackUnitScroll, m5stack_unit_scroll_ns

DEPENDENCIES = ["m5stack_unit_scroll"]

M5StackUnitScrollOutput = m5stack_unit_scroll_ns.class_(
    "M5StackUnitScrollOutput", output.FloatOutput
)
OutputChannel = m5stack_unit_scroll_ns.enum("OutputChannel", is_class=True)

CHANNELS = {
    "rgb_red": OutputChannel.RGB_RED,
    "rgb_green": OutputChannel.RGB_GREEN,
    "rgb_blue": OutputChannel.RGB_BLUE,
}

CONFIG_SCHEMA = output.FLOAT_OUTPUT_SCHEMA.extend(
    {
        cv.GenerateID(): cv.declare_id(M5StackUnitScrollOutput),
        cv.GenerateID(CONF_M5STACK_UNIT_SCROLL_ID): cv.use_id(M5StackUnitScroll),
        cv.Required(CONF_CHANNEL): cv.enum(CHANNELS, lower=True),
    }
)


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_ID])
    await output.register_output(var, config)
    await cg.register_parented(var, config[CONF_M5STACK_UNIT_SCROLL_ID])
    cg.add(var.set_channel(config[CONF_CHANNEL]))
