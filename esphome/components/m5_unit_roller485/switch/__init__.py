import esphome.codegen as cg
from esphome.components import switch
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLER485_ID, M5UnitRoller485, m5_unit_roller485_ns

DEPENDENCIES = ["m5_unit_roller485"]

CONF_MOTOR = "motor"
CONF_STALL_PROTECTION = "stall_protection"

M5UnitRoller485MotorSwitch = m5_unit_roller485_ns.class_(
    "M5UnitRoller485MotorSwitch", switch.Switch, cg.Parented.template(M5UnitRoller485)
)
M5UnitRoller485StallProtectionSwitch = m5_unit_roller485_ns.class_(
    "M5UnitRoller485StallProtectionSwitch",
    switch.Switch,
    cg.Parented.template(M5UnitRoller485),
)

CONFIG_SCHEMA = {
    cv.GenerateID(CONF_M5_UNIT_ROLLER485_ID): cv.use_id(M5UnitRoller485),
    # Off at boot unless restore_mode says otherwise; DISABLED keeps the unit's own state
    cv.Optional(CONF_MOTOR): switch.switch_schema(
        M5UnitRoller485MotorSwitch, icon="mdi:engine"
    ),
    cv.Optional(CONF_STALL_PROTECTION): switch.switch_schema(
        M5UnitRoller485StallProtectionSwitch,
        icon="mdi:shield-alert",
        entity_category=ENTITY_CATEGORY_CONFIG,
        default_restore_mode="DISABLED",
    ),
}


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_UNIT_ROLLER485_ID])
    switches = switch.sub_switches(config, parent=hub)
    await switches(CONF_MOTOR, hub.set_motor_switch)
    await switches(CONF_STALL_PROTECTION, hub.set_stall_protection_switch)
