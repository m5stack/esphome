import esphome.codegen as cg
from esphome.components import binary_sensor
import esphome.config_validation as cv
from esphome.types import ConfigType

from . import (
    CONF_M5STACK_UNIT_JOYSTICK2_ID,
    M5StackUnitJoystick2,
    m5stack_unit_joystick2_ns,
)

DEPENDENCIES = ["m5stack_unit_joystick2"]

M5StackUnitJoystick2Button = m5stack_unit_joystick2_ns.class_(
    "M5StackUnitJoystick2Button",
    binary_sensor.BinarySensor,
    cg.PollingComponent,
)

CONFIG_SCHEMA = (
    binary_sensor.binary_sensor_schema(
        M5StackUnitJoystick2Button, icon="mdi:gesture-tap-button"
    )
    .extend(
        {
            cv.GenerateID(CONF_M5STACK_UNIT_JOYSTICK2_ID): cv.use_id(
                M5StackUnitJoystick2
            ),
        }
    )
    .extend(cv.polling_component_schema("100ms"))
)


async def to_code(config: ConfigType) -> None:
    var = await binary_sensor.new_binary_sensor(config)
    await cg.register_component(var, config)
    await cg.register_parented(var, config[CONF_M5STACK_UNIT_JOYSTICK2_ID])
