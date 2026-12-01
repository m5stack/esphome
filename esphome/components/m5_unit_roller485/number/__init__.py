import esphome.codegen as cg
from esphome.components import number
import esphome.config_validation as cv
from esphome.const import (
    CONF_CURRENT,
    CONF_POSITION,
    CONF_SPEED,
    DEVICE_CLASS_CURRENT,
    UNIT_DEGREES,
    UNIT_MILLIAMP,
    UNIT_REVOLUTIONS_PER_MINUTE,
)
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLER485_ID, M5UnitRoller485, m5_unit_roller485_ns

DEPENDENCIES = ["m5_unit_roller485"]

CONF_POSITION_MAX_CURRENT = "position_max_current"
CONF_SPEED_MAX_CURRENT = "speed_max_current"

M5UnitRoller485Number = m5_unit_roller485_ns.class_(
    "M5UnitRoller485Number", number.Number, cg.Parented.template(M5UnitRoller485)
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

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_M5_UNIT_ROLLER485_ID): cv.use_id(M5UnitRoller485),
        **{
            cv.Optional(key): number.number_schema(M5UnitRoller485Number, **schema)
            for key, (_, schema, _, _, _) in NUMBERS.items()
        },
    }
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_UNIT_ROLLER485_ID])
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
