import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv
from esphome.const import (
    DEVICE_CLASS_EMPTY,
    ICON_ROTATE_RIGHT,
    STATE_CLASS_MEASUREMENT,
    UNIT_STEPS,
)
from esphome.types import ConfigType

from . import CONF_M5STACK_UNIT_STEP16_ID, M5StackUnitStep16, m5stack_unit_step16_ns

DEPENDENCIES = ["m5stack_unit_step16"]

M5StackUnitStep16Sensor = m5stack_unit_step16_ns.class_(
    "M5StackUnitStep16Sensor", sensor.Sensor, cg.PollingComponent
)

CONFIG_SCHEMA = (
    sensor.sensor_schema(
        M5StackUnitStep16Sensor,
        unit_of_measurement=UNIT_STEPS,
        icon=ICON_ROTATE_RIGHT,
        accuracy_decimals=0,
        device_class=DEVICE_CLASS_EMPTY,
        state_class=STATE_CLASS_MEASUREMENT,
    )
    .extend(
        {
            cv.GenerateID(CONF_M5STACK_UNIT_STEP16_ID): cv.use_id(M5StackUnitStep16),
        }
    )
    .extend(cv.polling_component_schema("60s"))
)


async def to_code(config: ConfigType) -> None:
    var = await sensor.new_sensor(config)
    await cg.register_component(var, config)
    await cg.register_parented(var, config[CONF_M5STACK_UNIT_STEP16_ID])
