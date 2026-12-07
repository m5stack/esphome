import esphome.codegen as cg
from esphome.components import binary_sensor
import esphome.config_validation as cv
from esphome.types import ConfigType

from .. import CONF_M5_CHAIN_PEDAL_ID, M5ChainPedal

DEPENDENCIES = ["m5_chain_pedal"]

CONF_PRESSED = "pressed"
CONF_SWITCH_STATE = "switch_state"

CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(CONF_M5_CHAIN_PEDAL_ID): cv.use_id(M5ChainPedal),
            # Read every update_interval; a tap shorter than that can be missed, the click event cannot
            cv.Optional(CONF_PRESSED): binary_sensor.binary_sensor_schema(
                icon="mdi:foot-print"
            ),
            # The state the pedal keeps in its switch work mode, flipped by each click
            cv.Optional(CONF_SWITCH_STATE): binary_sensor.binary_sensor_schema(
                icon="mdi:toggle-switch-outline"
            ),
        }
    ),
    cv.has_at_least_one_key(CONF_PRESSED, CONF_SWITCH_STATE),
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_CHAIN_PEDAL_ID])
    sensors = binary_sensor.sub_binary_sensors(config)
    await sensors(CONF_PRESSED, hub.set_pressed_binary_sensor)
    await sensors(CONF_SWITCH_STATE, hub.set_switch_state_binary_sensor)
