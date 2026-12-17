import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv
from esphome.const import (
    CONF_BATTERY_VOLTAGE,
    DEVICE_CLASS_CURRENT,
    DEVICE_CLASS_VOLTAGE,
    STATE_CLASS_MEASUREMENT,
    UNIT_MILLIAMP,
    UNIT_MILLIVOLT,
)

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, m5_powerhub_ns as m5_powerhub_ns

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]

CONF_BATTERY_CURRENT = "battery_current"

CONF_GROVE_RED_VOLTAGE = "grove_red_voltage"
CONF_GROVE_RED_CURRENT = "grove_red_current"

CONF_GROVE_BLUE_VOLTAGE = "grove_blue_voltage"
CONF_GROVE_BLUE_CURRENT = "grove_blue_current"

CONF_CAN_VOLTAGE = "can_voltage"
CONF_CAN_CURRENT = "can_current"

CONF_RS485_VOLTAGE = "rs485_voltage"
CONF_RS485_CURRENT = "rs485_current"

CONF_USB_VOLTAGE = "usb_voltage"
CONF_USB_CURRENT = "usb_current"


CONFIG_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_BATTERY_VOLTAGE): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIVOLT,
            device_class=DEVICE_CLASS_VOLTAGE,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_BATTERY_CURRENT): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIAMP,
            device_class=DEVICE_CLASS_CURRENT,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_CAN_VOLTAGE): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIVOLT,
            device_class=DEVICE_CLASS_VOLTAGE,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_CAN_CURRENT): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIAMP,
            device_class=DEVICE_CLASS_CURRENT,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_RS485_VOLTAGE): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIVOLT,
            device_class=DEVICE_CLASS_VOLTAGE,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_RS485_CURRENT): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIAMP,
            device_class=DEVICE_CLASS_CURRENT,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_USB_VOLTAGE): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIVOLT,
            device_class=DEVICE_CLASS_VOLTAGE,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_USB_CURRENT): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIAMP,
            device_class=DEVICE_CLASS_CURRENT,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_GROVE_RED_VOLTAGE): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIVOLT,
            device_class=DEVICE_CLASS_VOLTAGE,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_GROVE_RED_CURRENT): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIAMP,
            device_class=DEVICE_CLASS_CURRENT,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_GROVE_BLUE_VOLTAGE): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIVOLT,
            device_class=DEVICE_CLASS_VOLTAGE,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_GROVE_BLUE_CURRENT): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIAMP,
            device_class=DEVICE_CLASS_CURRENT,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
    }
).extend(BASE_SCHEMA)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_M5_POWERHUB_ID])
    sensors = sensor.sub_sensors(config)
    await sensors(CONF_BATTERY_VOLTAGE, lambda sens: hub.set_meter(0, sens))
    await sensors(CONF_BATTERY_CURRENT, lambda sens: hub.set_meter(1, sens))
    await sensors(CONF_CAN_VOLTAGE, lambda sens: hub.set_meter(2, sens))
    await sensors(CONF_CAN_CURRENT, lambda sens: hub.set_meter(3, sens))
    await sensors(CONF_RS485_VOLTAGE, lambda sens: hub.set_meter(4, sens))
    await sensors(CONF_RS485_CURRENT, lambda sens: hub.set_meter(5, sens))
    await sensors(CONF_USB_VOLTAGE, lambda sens: hub.set_meter(6, sens))
    await sensors(CONF_USB_CURRENT, lambda sens: hub.set_meter(7, sens))
    await sensors(CONF_GROVE_RED_VOLTAGE, lambda sens: hub.set_meter(8, sens))
    await sensors(CONF_GROVE_RED_CURRENT, lambda sens: hub.set_meter(9, sens))
    await sensors(CONF_GROVE_BLUE_VOLTAGE, lambda sens: hub.set_meter(10, sens))
    await sensors(CONF_GROVE_BLUE_CURRENT, lambda sens: hub.set_meter(11, sens))
