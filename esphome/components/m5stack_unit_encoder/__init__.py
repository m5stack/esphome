import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv
from esphome.types import ConfigType

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["i2c"]
DOMAIN = "m5stack_unit_encoder"
MULTI_CONF = True

CONF_M5STACK_UNIT_ENCODER_ID = "m5stack_unit_encoder_id"

m5stack_unit_encoder_ns = cg.esphome_ns.namespace("m5stack_unit_encoder")
M5StackUnitEncoder = m5stack_unit_encoder_ns.class_(
    "M5StackUnitEncoder", i2c.I2CDevice, cg.Component
)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(M5StackUnitEncoder),
    }
).extend(i2c.i2c_device_schema(0x40))


async def to_code(config: ConfigType) -> None:
    await i2c.new_i2c_component(config)
