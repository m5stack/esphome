import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv
from esphome.const import CONF_STATUS, ENTITY_CATEGORY_DIAGNOSTIC
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLER485_ID, M5UnitRoller485

DEPENDENCIES = ["m5_unit_roller485"]

CONF_PID_RESULT = "pid_result"

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_M5_UNIT_ROLLER485_ID): cv.use_id(M5UnitRoller485),
        cv.Optional(CONF_PID_RESULT): text_sensor.text_sensor_schema(
            icon="mdi:information-outline", entity_category=ENTITY_CATEGORY_DIAGNOSTIC
        ),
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
    await text_sensors(CONF_PID_RESULT, hub.set_pid_result_text_sensor)
