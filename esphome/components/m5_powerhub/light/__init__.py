import esphome.codegen as cg
from esphome.components import light
import esphome.config_validation as cv
from esphome.const import CONF_CHANNEL, CONF_OUTPUT_ID

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, m5_powerhub_ns

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]


PowerHubLight = m5_powerhub_ns.class_("PowerHubLight", light.LightOutput)
CHANNELS = {
    "USB_C": 0,
    "USB_A": 1,
    "GROVE_BLUE": 2,
    "RS485_CAN": 3,
    "GROVE_RED": 4,
    "CHARGE": 5,
    "POWER_LEFT": 6,
    "POWER_RIGHT": 7,
}
CONFIG_SCHEMA = (
    light.light_schema(PowerHubLight, light.LightType.RGB)
    .extend({cv.Required(CONF_CHANNEL): cv.enum(CHANNELS, upper=True)})
    .extend(BASE_SCHEMA)
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_OUTPUT_ID], config[CONF_CHANNEL])
    await light.register_light(var, config)
    await cg.register_parented(var, config[CONF_M5_POWERHUB_ID])
