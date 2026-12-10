import esphome.codegen as cg
from esphome.components import output
import esphome.config_validation as cv
from esphome.const import CONF_CHANNEL, CONF_ID
from esphome.types import ConfigType

from .. import CONF_M5STACK_UNIT_ENCODER_ID, M5StackUnitEncoder, m5stack_unit_encoder_ns

DEPENDENCIES = ["m5stack_unit_encoder"]

M5StackUnitEncoderLedOutput = m5stack_unit_encoder_ns.class_(
    "M5StackUnitEncoderLedOutput", output.FloatOutput
)
LedColorChannel = m5stack_unit_encoder_ns.enum("LedColorChannel", is_class=True)

CONF_LED_INDEX = "led_index"

CHANNELS = {
    "red": LedColorChannel.LED_RED,
    "green": LedColorChannel.LED_GREEN,
    "blue": LedColorChannel.LED_BLUE,
}

CONFIG_SCHEMA = output.FLOAT_OUTPUT_SCHEMA.extend(
    {
        cv.GenerateID(): cv.declare_id(M5StackUnitEncoderLedOutput),
        cv.GenerateID(CONF_M5STACK_UNIT_ENCODER_ID): cv.use_id(M5StackUnitEncoder),
        cv.Required(CONF_LED_INDEX): cv.int_range(min=0, max=1),
        cv.Required(CONF_CHANNEL): cv.enum(CHANNELS, lower=True),
    }
)


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_ID])
    await output.register_output(var, config)
    await cg.register_parented(var, config[CONF_M5STACK_UNIT_ENCODER_ID])
    cg.add(var.set_led_index(config[CONF_LED_INDEX]))
    cg.add(var.set_channel(config[CONF_CHANNEL]))
