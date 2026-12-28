import esphome.codegen as cg
from esphome.components import button
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLER485_ID, M5UnitRoller485, m5_unit_roller485_ns

DEPENDENCIES = ["m5_unit_roller485"]

CONF_RESET_STALL = "reset_stall"
CONF_RESTORE_PID = "restore_pid"

M5UnitRoller485ResetStallButton = m5_unit_roller485_ns.class_(
    "M5UnitRoller485ResetStallButton",
    button.Button,
    cg.Parented.template(M5UnitRoller485),
)

M5UnitRoller485RestorePIDButton = m5_unit_roller485_ns.class_(
    "M5UnitRoller485RestorePIDButton",
    button.Button,
    cg.Parented.template(M5UnitRoller485),
)

CONFIG_SCHEMA = {
    cv.GenerateID(CONF_M5_UNIT_ROLLER485_ID): cv.use_id(M5UnitRoller485),
    cv.Optional(CONF_RESTORE_PID): button.button_schema(
        M5UnitRoller485RestorePIDButton,
        icon="mdi:restore",
        entity_category=ENTITY_CATEGORY_CONFIG,
    ),
    # Clears a stall, so the motor can run again
    cv.Optional(CONF_RESET_STALL): button.button_schema(
        M5UnitRoller485ResetStallButton, icon="mdi:restart-alert"
    ),
}


async def to_code(config: ConfigType) -> None:
    for key in (CONF_RESET_STALL, CONF_RESTORE_PID):
        if (conf := config.get(key)) is not None:
            var = await button.new_button(conf)
            await cg.register_parented(var, config[CONF_M5_UNIT_ROLLER485_ID])
