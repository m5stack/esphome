import esphome.codegen as cg
from esphome.components import button
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLERCAN_ID, M5UnitRollerCAN, m5_unit_rollercan_ns

DEPENDENCIES = ["m5_unit_rollercan"]

CONF_RESET_STALL = "reset_stall"
CONF_RESTORE_PID = "restore_pid"

M5UnitRollerCANResetStallButton = m5_unit_rollercan_ns.class_(
    "M5UnitRollerCANResetStallButton",
    button.Button,
    cg.Parented.template(M5UnitRollerCAN),
)

CONFIG_SCHEMA = {
    cv.GenerateID(CONF_M5_UNIT_ROLLERCAN_ID): cv.use_id(M5UnitRollerCAN),
    cv.Optional(CONF_RESTORE_PID): button.button_schema(
        button.ApplyButton, icon="mdi:restore", entity_category=ENTITY_CATEGORY_CONFIG
    ),
    # Clears a stall, so the motor can run again
    cv.Optional(CONF_RESET_STALL): button.button_schema(
        M5UnitRollerCANResetStallButton, icon="mdi:restart-alert"
    ),
}


async def to_code(config: ConfigType) -> None:
    if (conf := config.get(CONF_RESET_STALL)) is not None:
        var = await button.new_button(conf)
        await cg.register_parented(var, config[CONF_M5_UNIT_ROLLERCAN_ID])

    hub = await cg.get_variable(config[CONF_M5_UNIT_ROLLERCAN_ID])
    buttons = button.sub_buttons(config, parent=hub)
    await buttons(CONF_RESTORE_PID, None, apply="restore_pid()")
