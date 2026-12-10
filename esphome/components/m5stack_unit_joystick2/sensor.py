import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv
from esphome.const import CONF_MODE, DEVICE_CLASS_EMPTY, STATE_CLASS_MEASUREMENT
from esphome.types import ConfigType

from . import (
    CONF_M5STACK_UNIT_JOYSTICK2_ID,
    M5StackUnitJoystick2,
    m5stack_unit_joystick2_ns,
)

DEPENDENCIES = ["m5stack_unit_joystick2"]

CONF_AXIS = "axis"
M5StackUnitJoystick2Sensor = m5stack_unit_joystick2_ns.class_(
    "M5StackUnitJoystick2Sensor", sensor.Sensor, cg.PollingComponent
)
Axis = m5stack_unit_joystick2_ns.enum("Axis", is_class=True)
OutputMode = m5stack_unit_joystick2_ns.enum("OutputMode", is_class=True)

AXES = {
    "X": Axis.AXIS_X,
    "Y": Axis.AXIS_Y,
}
MODES = {
    "ADC_16BIT": OutputMode.MODE_ADC_16BIT,
    "ADC_8BIT": OutputMode.MODE_ADC_8BIT,
    "OFFSET_12BIT": OutputMode.MODE_OFFSET_12BIT,
    "OFFSET_8BIT": OutputMode.MODE_OFFSET_8BIT,
}

CONFIG_SCHEMA = (
    sensor.sensor_schema(
        M5StackUnitJoystick2Sensor,
        icon="mdi:axis-arrow",
        accuracy_decimals=0,
        device_class=DEVICE_CLASS_EMPTY,
        state_class=STATE_CLASS_MEASUREMENT,
    )
    .extend(
        {
            cv.GenerateID(CONF_M5STACK_UNIT_JOYSTICK2_ID): cv.use_id(
                M5StackUnitJoystick2
            ),
            cv.Optional(CONF_AXIS, default="X"): cv.enum(AXES, upper=True),
            cv.Optional(CONF_MODE, default="OFFSET_12BIT"): cv.enum(
                MODES, upper=True, space="_"
            ),
        }
    )
    .extend(cv.polling_component_schema("100ms"))
)


async def to_code(config: ConfigType) -> None:
    var = await sensor.new_sensor(config)
    await cg.register_component(var, config)
    await cg.register_parented(var, config[CONF_M5STACK_UNIT_JOYSTICK2_ID])
    cg.add(var.set_axis(AXES[config[CONF_AXIS]]))
    cg.add(var.set_mode(MODES[config[CONF_MODE]]))
