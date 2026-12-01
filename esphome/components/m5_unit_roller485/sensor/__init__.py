import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv
from esphome.const import (
    CONF_CURRENT,
    CONF_POSITION,
    CONF_SPEED,
    CONF_TEMPERATURE,
    CONF_VOLTAGE,
    DEVICE_CLASS_CURRENT,
    DEVICE_CLASS_TEMPERATURE,
    DEVICE_CLASS_VOLTAGE,
    ENTITY_CATEGORY_DIAGNOSTIC,
    STATE_CLASS_MEASUREMENT,
    UNIT_CELSIUS,
    UNIT_DEGREES,
    UNIT_MILLIAMP,
    UNIT_REVOLUTIONS_PER_MINUTE,
    UNIT_VOLT,
)
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLER485_ID, M5UnitRoller485

DEPENDENCIES = ["m5_unit_roller485"]

CONF_ENCODER = "encoder"

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_M5_UNIT_ROLLER485_ID): cv.use_id(M5UnitRoller485),
        cv.Optional(CONF_SPEED): sensor.sensor_schema(
            unit_of_measurement=UNIT_REVOLUTIONS_PER_MINUTE,
            icon="mdi:rotate-right",
            accuracy_decimals=0,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_POSITION): sensor.sensor_schema(
            unit_of_measurement=UNIT_DEGREES,
            icon="mdi:angle-acute",
            accuracy_decimals=1,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_CURRENT): sensor.sensor_schema(
            unit_of_measurement=UNIT_MILLIAMP,
            device_class=DEVICE_CLASS_CURRENT,
            accuracy_decimals=0,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
        cv.Optional(CONF_VOLTAGE): sensor.sensor_schema(
            unit_of_measurement=UNIT_VOLT,
            device_class=DEVICE_CLASS_VOLTAGE,
            accuracy_decimals=2,
            state_class=STATE_CLASS_MEASUREMENT,
            entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        ),
        cv.Optional(CONF_TEMPERATURE): sensor.sensor_schema(
            unit_of_measurement=UNIT_CELSIUS,
            device_class=DEVICE_CLASS_TEMPERATURE,
            accuracy_decimals=0,
            state_class=STATE_CLASS_MEASUREMENT,
            entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
        ),
        # The dial count, which follows the shaft in encoder mode
        cv.Optional(CONF_ENCODER): sensor.sensor_schema(
            icon="mdi:counter",
            accuracy_decimals=0,
            state_class=STATE_CLASS_MEASUREMENT,
        ),
    }
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_UNIT_ROLLER485_ID])
    sensors = sensor.sub_sensors(config)
    await sensors(CONF_SPEED, hub.set_speed_sensor)
    await sensors(CONF_POSITION, hub.set_position_sensor)
    await sensors(CONF_CURRENT, hub.set_current_sensor)
    await sensors(CONF_VOLTAGE, hub.set_voltage_sensor)
    await sensors(CONF_TEMPERATURE, hub.set_temperature_sensor)
    await sensors(CONF_ENCODER, hub.set_encoder_sensor)
