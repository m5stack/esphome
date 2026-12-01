import esphome.codegen as cg
from esphome.components import select
import esphome.config_validation as cv
from esphome.const import CONF_MODE
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLER485_ID, M5UnitRoller485, m5_unit_roller485_ns

DEPENDENCIES = ["m5_unit_roller485"]

M5UnitRoller485ModeSelect = m5_unit_roller485_ns.class_(
    "M5UnitRoller485ModeSelect", select.Select, cg.Parented.template(M5UnitRoller485)
)

# In the order of the unit's mode numbers, from 1
MODES = ["Speed", "Position", "Current", "Encoder"]

CONFIG_SCHEMA = {
    cv.GenerateID(CONF_M5_UNIT_ROLLER485_ID): cv.use_id(M5UnitRoller485),
    cv.Optional(CONF_MODE): select.select_schema(
        M5UnitRoller485ModeSelect, icon="mdi:cog"
    ),
}


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_UNIT_ROLLER485_ID])
    selects = select.sub_selects(config, parent=hub)
    await selects(CONF_MODE, hub.set_mode_select, options=MODES)
