import esphome.codegen as cg
from esphome.components import switch
import esphome.config_validation as cv
from esphome.const import CONF_CHANNEL, ICON_POWER

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, m5_powerhub_ns

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]


PowerSwitch = m5_powerhub_ns.class_("PowerSwitch", switch.Switch, cg.Component)
CHANNELS = {
    "LED": 0,
    "USB": 1,
    "GROVE_RED": 2,
    "GROVE_BLUE": 3,
    "RS485_CAN": 4,
    "VAMETER": 5,
    "CHARGE": 6,
    "RS485_CAN_DIRECTION": 0x24,
}
CONFIG_SCHEMA = (
    switch.switch_schema(PowerSwitch, icon=ICON_POWER)
    .extend(cv.COMPONENT_SCHEMA)
    .extend({cv.Required(CONF_CHANNEL): cv.enum(CHANNELS, upper=True)})
    .extend(BASE_SCHEMA)
)


async def to_code(config):
    var = await switch.new_switch(config, config[CONF_CHANNEL])
    await cg.register_component(var, config)
    await cg.register_parented(var, config[CONF_M5_POWERHUB_ID])
