from esphome.automation import parent_ref
import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv
from esphome.const import (
    CONF_BATTERY_LEVEL,
    CONF_BATTERY_VOLTAGE,
    DEVICE_CLASS_BATTERY,
    DEVICE_CLASS_CURRENT,
    DEVICE_CLASS_VOLTAGE,
    STATE_CLASS_MEASUREMENT,
    UNIT_MILLIAMP,
    UNIT_MILLIVOLT,
    UNIT_PERCENT,
)

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, METER_PUBLISHER

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]

CONF_CAPACITY_MAH = "capacity_mah"
CONF_RESISTANCE_MOHM = "resistance_mohm"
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
        cv.Optional(CONF_BATTERY_LEVEL): sensor.sensor_schema(
            device_class=DEVICE_CLASS_BATTERY,
            unit_of_measurement=UNIT_PERCENT,
            state_class=STATE_CLASS_MEASUREMENT,
            accuracy_decimals=0,
        ).extend(
            {
                cv.Optional(CONF_CAPACITY_MAH, default=0): cv.int_range(
                    min=0, max=65535
                ),
                cv.Optional(CONF_RESISTANCE_MOHM, default=0): cv.int_range(
                    min=0, max=500
                ),
            }
        ),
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
    meters = METER_PUBLISHER.param("meters")
    if (level := await sensors(CONF_BATTERY_LEVEL, None)) is not None:
        cg.add_define("USE_M5_POWERHUB_BATTERY_LEVEL")
        settings = config[CONF_BATTERY_LEVEL]
        METER_PUBLISHER.add(
            hub,
            parent_ref(level).publish_state(
                parent_ref(hub).estimate_battery(
                    meters, settings[CONF_CAPACITY_MAH], settings[CONF_RESISTANCE_MOHM]
                )
            ),
        )
    for index, key in enumerate(
        (
            CONF_BATTERY_VOLTAGE,
            CONF_BATTERY_CURRENT,
            CONF_CAN_VOLTAGE,
            CONF_CAN_CURRENT,
            CONF_RS485_VOLTAGE,
            CONF_RS485_CURRENT,
            CONF_USB_VOLTAGE,
            CONF_USB_CURRENT,
            CONF_GROVE_RED_VOLTAGE,
            CONF_GROVE_RED_CURRENT,
            CONF_GROVE_BLUE_VOLTAGE,
            CONF_GROVE_BLUE_CURRENT,
        )
    ):
        if (var := await sensors(key, None)) is not None:
            METER_PUBLISHER.add(hub, parent_ref(var).publish_state(meters.value(index)))
