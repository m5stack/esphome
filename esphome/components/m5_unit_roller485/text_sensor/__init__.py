import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv
from esphome.const import CONF_STATUS, ENTITY_CATEGORY_DIAGNOSTIC
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLER485_ID, M5UnitRoller485

DEPENDENCIES = ["m5_unit_roller485"]

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_M5_UNIT_ROLLER485_ID): cv.use_id(M5UnitRoller485),
        # Standby, Running, Over voltage, Stalled or Error
        cv.Optional(CONF_STATUS): text_sensor.text_sensor_schema(
            icon="mdi:engine", entity_category=ENTITY_CATEGORY_DIAGNOSTIC
        ),
    }
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_UNIT_ROLLER485_ID])
    text_sensors = text_sensor.sub_text_sensors(config)
    await text_sensors(CONF_STATUS, hub.set_status_text_sensor)
