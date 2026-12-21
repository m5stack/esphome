from esphome.automation import parent_ref
import esphome.codegen as cg
from esphome.components import switch
import esphome.config_validation as cv
from esphome.const import CONF_CHANNEL, ENTITY_CATEGORY_CONFIG, ICON_POWER

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, RESTORE_SWITCHES

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]


CHANNELS = {
    "LED": 0,
    "USB": 1,
    "GROVE_RED": 2,
    "GROVE_BLUE": 3,
    "RS485_CAN": 4,
    "VAMETER": 5,
    "CHARGE": 6,
}
CONFIG_SCHEMA = (
    switch.switch_schema(
        switch.ApplySwitch, icon=ICON_POWER, entity_category=ENTITY_CATEGORY_CONFIG
    )
    .extend({cv.Required(CONF_CHANNEL): cv.enum(CHANNELS, upper=True)})
    .extend(BASE_SCHEMA)
)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_M5_POWERHUB_ID])
    reg = CHANNELS[config[CONF_CHANNEL]]
    var = await switch.sub_switches(config, parent=hub).create(
        config, None, apply=f"set_byte({reg}, state)", publish="on_success"
    )
    RESTORE_SWITCHES.add(hub, parent_ref(var).restore())
