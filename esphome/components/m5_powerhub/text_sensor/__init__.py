import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]

CONF_CHARGE_STATUS = "charge_status"
CONF_VIN_STATUS = "vin_status"

ICON_POWER_PLUG_BATTERY = "mdi:power-plug-battery"
ICON_POWER_PLUG = "mdi:power-plug"
CONFIG_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_CHARGE_STATUS): text_sensor.text_sensor_schema(
            icon=ICON_POWER_PLUG_BATTERY,
        ),
        cv.Optional(CONF_VIN_STATUS): text_sensor.text_sensor_schema(
            icon=ICON_POWER_PLUG,
        ),
    }
).extend(BASE_SCHEMA)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_M5_POWERHUB_ID])
    sensors = text_sensor.sub_text_sensors(config)
    await sensors(CONF_CHARGE_STATUS, hub.set_charge_status)
    await sensors(CONF_VIN_STATUS, hub.set_vin_status)
