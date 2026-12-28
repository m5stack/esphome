import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv
from esphome.types import ConfigType

CODEOWNERS = ["@allen1279960730"]
DEPENDENCIES = ["i2c"]
DOMAIN = "m5_unit_rollercan"
MULTI_CONF = True

CONF_M5_UNIT_ROLLERCAN_ID = "m5_unit_rollercan_id"

m5_unit_rollercan_ns = cg.esphome_ns.namespace("m5_unit_rollercan")
M5UnitRollerCAN = m5_unit_rollercan_ns.class_(
    "M5UnitRollerCAN", i2c.I2CDevice, cg.PollingComponent
)

CONFIG_SCHEMA = (
    cv.Schema({cv.GenerateID(): cv.declare_id(M5UnitRollerCAN)})
    .extend(cv.polling_component_schema("1s"))
    .extend(i2c.i2c_device_schema(0x64))
)


async def to_code(config: ConfigType) -> None:
    await i2c.new_i2c_component(config)
