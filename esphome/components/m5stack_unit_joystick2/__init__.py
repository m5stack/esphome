import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv
from esphome.types import ConfigType

CODEOWNERS = ["@ItsRebaseTime", "@m5stack"]
DEPENDENCIES = ["i2c"]
AUTO_LOAD = ["binary_sensor", "output", "sensor"]
DOMAIN = "m5stack_unit_joystick2"
MULTI_CONF = True

CONF_M5STACK_UNIT_JOYSTICK2_ID = "m5stack_unit_joystick2_id"

m5stack_unit_joystick2_ns = cg.esphome_ns.namespace("m5stack_unit_joystick2")
M5StackUnitJoystick2 = m5stack_unit_joystick2_ns.class_(
    "M5StackUnitJoystick2", i2c.I2CDevice, cg.Component
)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(M5StackUnitJoystick2),
    }
).extend(i2c.i2c_device_schema(0x63))


async def to_code(config: ConfigType) -> None:
    await i2c.new_i2c_component(config)
