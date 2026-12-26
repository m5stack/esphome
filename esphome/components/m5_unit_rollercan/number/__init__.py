import esphome.codegen as cg
from esphome.components import number
import esphome.config_validation as cv
from esphome.const import (
    CONF_CURRENT,
    CONF_MODE,
    CONF_POSITION,
    CONF_SPEED,
    DEVICE_CLASS_CURRENT,
    ENTITY_CATEGORY_CONFIG,
    UNIT_DEGREES,
    UNIT_MILLIAMP,
    UNIT_REVOLUTIONS_PER_MINUTE,
)
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLERCAN_ID, M5UnitRollerCAN, m5_unit_rollercan_ns

DEPENDENCIES = ["m5_unit_rollercan"]

CONF_POSITION_MAX_CURRENT = "position_max_current"
CONF_SPEED_MAX_CURRENT = "speed_max_current"

M5UnitRollerCANNumber = m5_unit_rollercan_ns.class_(
    "M5UnitRollerCANNumber", number.Number, cg.Parented.template(M5UnitRollerCAN)
)

M5UnitRollerCANPIDNumber = m5_unit_rollercan_ns.class_(
    "M5UnitRollerCANPIDNumber", number.Number, cg.Parented.template(M5UnitRollerCAN)
)

_SPEED = {"unit_of_measurement": UNIT_REVOLUTIONS_PER_MINUTE, "icon": "mdi:speedometer"}
_POSITION = {"unit_of_measurement": UNIT_DEGREES, "icon": "mdi:angle-acute"}
_CURRENT = {"unit_of_measurement": UNIT_MILLIAMP, "device_class": DEVICE_CLASS_CURRENT}

# key: (register, schema arguments, min, max, step); the unit holds each value in hundredths
NUMBERS = {
    CONF_SPEED: (0x40, _SPEED, -21000, 21000, 1),
    CONF_SPEED_MAX_CURRENT: (0x50, _CURRENT, 0, 1200, 1),
    CONF_POSITION: (0x80, _POSITION, -21474836, 21474836, 0.01),
    CONF_POSITION_MAX_CURRENT: (0x20, _CURRENT, 0, 1200, 1),
    CONF_CURRENT: (0xB0, _CURRENT, -1200, 1200, 1),
}

PID_NUMBERS = {
    "speed_kp": (0x70, 42949, 0.00001),
    "speed_ki": (0x74, 429, 0.0000001),
    "speed_kd": (0x78, 42949, 0.00001),
    "position_kp": (0xA0, 42949, 0.00001),
    "position_ki": (0xA4, 429, 0.0000001),
    "position_kd": (0xA8, 42949, 0.00001),
}

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_M5_UNIT_ROLLERCAN_ID): cv.use_id(M5UnitRollerCAN),
        **{
            cv.Optional(key): number.number_schema(
                M5UnitRollerCANPIDNumber,
                icon="mdi:tune",
                entity_category=ENTITY_CATEGORY_CONFIG,
            ).extend(
                {
                    cv.Optional(CONF_MODE, default="BOX"): cv.enum(
                        number.NUMBER_MODES, upper=True
                    )
                }
            )
            for key in PID_NUMBERS
        },
        **{
            cv.Optional(key): number.number_schema(M5UnitRollerCANNumber, **schema)
            for key, (_, schema, _, _, _) in NUMBERS.items()
        },
    }
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_UNIT_ROLLERCAN_ID])
    numbers = number.sub_numbers(config, parent=hub)
    for key, (register, _, min_value, max_value, step) in NUMBERS.items():
        await numbers(
            key,
            lambda var, register=register: hub.add_target_number(register, var),
            register,
            min_value=min_value,
            max_value=max_value,
            step=step,
        )

    for key, (register, max_value, step) in PID_NUMBERS.items():
        await numbers(
            key,
            lambda var, register=register: hub.add_pid_number(register, var),
            register,
            min_value=0,
            max_value=max_value,
            step=step,
        )
