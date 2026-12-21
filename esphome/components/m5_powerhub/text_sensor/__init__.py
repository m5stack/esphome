import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, STATUS_PUBLISHER, m5_powerhub_ns

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]

CONF_VIN_STATUS = "vin_status"

ICON_POWER_PLUG = "mdi:power-plug"
CONFIG_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_VIN_STATUS): text_sensor.text_sensor_schema(
            icon=ICON_POWER_PLUG,
        ),
    }
).extend(BASE_SCHEMA)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_M5_POWERHUB_ID])
    sensors = text_sensor.sub_text_sensors(config)
    if (var := await sensors(CONF_VIN_STATUS, None)) is not None:
        text_sensor.add_table_on_change(
            STATUS_PUBLISHER,
            hub,
            var,
            STATUS_PUBLISHER.param("status"),
            cg.RegisterField(register=1, shift=0, mask=3),
            table=m5_powerhub_ns.namespace("StatusStrings"),
            first=0,
        )
