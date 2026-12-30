import esphome.codegen as cg
from esphome.components import light
import esphome.config_validation as cv
from esphome.const import CONF_CHANNEL, CONF_OUTPUT_ID
from esphome.types import ConfigType

from .. import (
    CONF_M5STACK_8ENCODER_ID,
    DOMAIN,
    M5Stack8Encoder,
    m5stack_8encoder_ns,
    unique_platform_key,
)

DEPENDENCIES = ["m5stack_8encoder"]

M5Stack8EncoderRGBLight = m5stack_8encoder_ns.class_(
    "M5Stack8EncoderRGBLight", light.LightOutput
)

CONFIG_SCHEMA = light.light_schema(
    M5Stack8EncoderRGBLight, light.LightType.RGB
).extend(
    {
        cv.GenerateID(CONF_M5STACK_8ENCODER_ID): cv.use_id(M5Stack8Encoder),
        cv.Required(CONF_CHANNEL): cv.int_range(min=1, max=9),
    }
)


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_OUTPUT_ID])
    await light.register_light(var, config)
    parent = await cg.get_variable(config[CONF_M5STACK_8ENCODER_ID])
    cg.add(var.set_parent(parent))
    cg.add(var.set_channel(config[CONF_CHANNEL]))


FINAL_VALIDATE_SCHEMA = unique_platform_key(
    domain="light",
    platform=DOMAIN,
    keys=(CONF_M5STACK_8ENCODER_ID, CONF_CHANNEL),
    message="Each 8Encoder RGB light channel can only be configured once per hub",
)
