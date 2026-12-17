from esphome.automation import parent_ref
import esphome.codegen as cg
from esphome.components import binary_sensor
import esphome.config_validation as cv
from esphome.const import CONF_BUTTON

from .. import BASE_SCHEMA, BUTTON_PUBLISHER, CONF_M5_POWERHUB_ID

DEPENDENCIES = ["m5_powerhub"]

ICON_GESTURE_TAP_BUTTON = "mdi:gesture-tap-button"

CONFIG_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_BUTTON): binary_sensor.binary_sensor_schema(
            icon=ICON_GESTURE_TAP_BUTTON
        )
    }
).extend(BASE_SCHEMA)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_M5_POWERHUB_ID])
    sensors = binary_sensor.sub_binary_sensors(config)
    if (var := await sensors(CONF_BUTTON, None)) is not None:
        BUTTON_PUBLISHER.add(
            hub, parent_ref(var).publish_state(BUTTON_PUBLISHER.param("pressed"))
        )
