import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["i2c"]
DOMAIN = "m5_powerhub"
CONF_M5_POWERHUB_ID = "m5_powerhub_id"

m5_powerhub_ns = cg.esphome_ns.namespace("m5_powerhub")
PowerHub = m5_powerhub_ns.class_("PowerHub", cg.PollingComponent, i2c.I2CDevice)


BASE_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_M5_POWERHUB_ID): cv.use_id(PowerHub),
    }
)

CONFIG_SCHEMA = (
    cv.Schema({cv.GenerateID(): cv.declare_id(PowerHub)})
    .extend(i2c.i2c_device_schema(0x50))  # Default STM32 address
    .extend(cv.polling_component_schema("10s"))
)


async def to_code(config):
    await i2c.new_i2c_component(config)
