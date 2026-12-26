import esphome.codegen as cg
from esphome.components import select
import esphome.config_validation as cv
from esphome.const import CONF_MODE
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLERCAN_ID, M5UnitRollerCAN, m5_unit_rollercan_ns

DEPENDENCIES = ["m5_unit_rollercan"]

M5UnitRollerCANModeSelect = m5_unit_rollercan_ns.class_(
    "M5UnitRollerCANModeSelect", select.Select, cg.Parented.template(M5UnitRollerCAN)
)

# In the order of the unit's mode numbers, from 1
MODES = ["Speed", "Position", "Current", "Encoder"]

CONFIG_SCHEMA = {
    cv.GenerateID(CONF_M5_UNIT_ROLLERCAN_ID): cv.use_id(M5UnitRollerCAN),
    cv.Optional(CONF_MODE): select.select_schema(
        M5UnitRollerCANModeSelect, icon="mdi:cog"
    ),
}


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_UNIT_ROLLERCAN_ID])
    selects = select.sub_selects(config, parent=hub)
    await selects(CONF_MODE, hub.set_mode_select, options=MODES)
