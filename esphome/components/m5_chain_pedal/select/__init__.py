import esphome.codegen as cg
from esphome.components import select
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG
from esphome.types import ConfigType

from .. import CONF_M5_CHAIN_PEDAL_ID, M5ChainPedal

DEPENDENCIES = ["m5_chain_pedal"]

CONF_WORK_MODE = "work_mode"

# Indexed by the pedal's work mode code
WORK_MODES = ["Single click", "Switch"]

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_M5_CHAIN_PEDAL_ID): cv.use_id(M5ChainPedal),
        cv.Optional(CONF_WORK_MODE): select.select_schema(
            select.ApplySelect,
            entity_category=ENTITY_CATEGORY_CONFIG,
            icon="mdi:cog",
        ),
    }
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_CHAIN_PEDAL_ID])
    selects = select.sub_selects(config, parent=hub)
    await selects(
        CONF_WORK_MODE,
        hub.set_work_mode_select,
        options=WORK_MODES,
        apply="set_work_mode(index)",
    )
