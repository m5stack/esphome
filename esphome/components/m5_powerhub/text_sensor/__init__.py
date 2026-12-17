import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, STATUS_PUBLISHER, m5_powerhub_ns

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
    for register, key in enumerate((CONF_CHARGE_STATUS, CONF_VIN_STATUS)):
        if (var := await sensors(key, None)) is not None:
            text_sensor.add_table_on_change(
                STATUS_PUBLISHER,
                hub,
                var,
                STATUS_PUBLISHER.param("status"),
                cg.RegisterField(register=register, shift=0, mask=3),
                table=m5_powerhub_ns.namespace("StatusStrings"),
                first=register * 3,
            )
