import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv
from esphome.types import ConfigType

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["i2c"]
DOMAIN = "m5_unit_roller485"
MULTI_CONF = True

CONF_M5_UNIT_ROLLER485_ID = "m5_unit_roller485_id"

m5_unit_roller485_ns = cg.esphome_ns.namespace("m5_unit_roller485")
M5UnitRoller485 = m5_unit_roller485_ns.class_(
    "M5UnitRoller485", i2c.I2CDevice, cg.PollingComponent
)

CONFIG_SCHEMA = (
    cv.Schema({cv.GenerateID(): cv.declare_id(M5UnitRoller485)})
    .extend(cv.polling_component_schema("1s"))
    .extend(i2c.i2c_device_schema(0x64))
)


async def to_code(config: ConfigType) -> None:
    await i2c.new_i2c_component(config)
