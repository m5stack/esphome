import esphome.codegen as cg
from esphome.components import event
import esphome.config_validation as cv
from esphome.types import ConfigType

from .. import CONF_M5_CHAIN_PEDAL_ID, M5ChainPedal

DEPENDENCIES = ["m5_chain_pedal"]

CONFIG_SCHEMA = event.event_schema(icon="mdi:foot-print").extend(
    {
        cv.GenerateID(): cv.declare_id(event.Event),
        cv.GenerateID(CONF_M5_CHAIN_PEDAL_ID): cv.use_id(M5ChainPedal),
    }
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_CHAIN_PEDAL_ID])
    var = await event.new_event(config, event_types=["click"])
    cg.add(hub.set_click_event(var))
