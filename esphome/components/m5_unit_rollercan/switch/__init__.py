import esphome.codegen as cg
from esphome.components import switch
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLERCAN_ID, M5UnitRollerCAN, m5_unit_rollercan_ns

DEPENDENCIES = ["m5_unit_rollercan"]

CONF_MOTOR = "motor"
CONF_STALL_PROTECTION = "stall_protection"

M5UnitRollerCANMotorSwitch = m5_unit_rollercan_ns.class_(
    "M5UnitRollerCANMotorSwitch", switch.Switch, cg.Parented.template(M5UnitRollerCAN)
)
M5UnitRollerCANStallProtectionSwitch = m5_unit_rollercan_ns.class_(
    "M5UnitRollerCANStallProtectionSwitch",
    switch.Switch,
    cg.Parented.template(M5UnitRollerCAN),
)

CONFIG_SCHEMA = {
    cv.GenerateID(CONF_M5_UNIT_ROLLERCAN_ID): cv.use_id(M5UnitRollerCAN),
    # Off at boot unless restore_mode says otherwise; DISABLED keeps the unit's own state
    cv.Optional(CONF_MOTOR): switch.switch_schema(
        M5UnitRollerCANMotorSwitch, icon="mdi:engine"
    ),
    cv.Optional(CONF_STALL_PROTECTION): switch.switch_schema(
        M5UnitRollerCANStallProtectionSwitch,
        icon="mdi:shield-alert",
        entity_category=ENTITY_CATEGORY_CONFIG,
        default_restore_mode="DISABLED",
    ),
}


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_UNIT_ROLLERCAN_ID])
    switches = switch.sub_switches(config, parent=hub)
    await switches(CONF_MOTOR, hub.set_motor_switch)
    await switches(CONF_STALL_PROTECTION, hub.set_stall_protection_switch)
