import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv
from esphome.const import (
    CONF_ID as CONF_ID,
    ENTITY_CATEGORY_DIAGNOSTIC as ENTITY_CATEGORY_DIAGNOSTIC,
    ICON_CHIP as ICON_CHIP,
)

from .. import BASE_SCHEMA, CONF_POWER_HUB_ID

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]

CONF_CHARGE_STATUS = "charge_status"
CONF_VIN_STATUS = "vin_status"
CONF_FIRMWARE_VER = "firmware_ver"
CONF_BOOTLOADER_VER = "bootloader_ver"

ICON_POWER_PLUG_BATTERY = "mdi:power-plug-battery"
ICON_POWER_PLUG = "mdi:power-plug"
CONFIG_SCHEMA = (
    cv.Schema(
        {
            cv.Optional(CONF_CHARGE_STATUS): text_sensor.text_sensor_schema(
                icon=ICON_POWER_PLUG_BATTERY,
            ),
            cv.Optional(CONF_VIN_STATUS): text_sensor.text_sensor_schema(
                icon=ICON_POWER_PLUG,
            ),
        }
    )
    .extend(BASE_SCHEMA)
    .extend(cv.polling_component_schema("10s"))
)


async def to_code(config):

    powerhub = await cg.get_variable(config[CONF_POWER_HUB_ID])

    if CONF_CHARGE_STATUS in config:
        ts = await text_sensor.new_text_sensor(config[CONF_CHARGE_STATUS])
        cg.add(powerhub.set_charge_status_text_sensor(ts))

    if CONF_VIN_STATUS in config:
        ts = await text_sensor.new_text_sensor(config[CONF_VIN_STATUS])
        cg.add(powerhub.set_vin_status_text_sensor(ts))
