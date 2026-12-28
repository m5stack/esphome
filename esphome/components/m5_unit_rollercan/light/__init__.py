import esphome.codegen as cg
from esphome.components import light
import esphome.config_validation as cv
from esphome.const import CONF_OUTPUT_ID
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLERCAN_ID, M5UnitRollerCAN, m5_unit_rollercan_ns

DEPENDENCIES = ["m5_unit_rollercan"]

M5UnitRollerCANLight = m5_unit_rollercan_ns.class_(
    "M5UnitRollerCANLight", light.LightOutput, cg.Parented.template(M5UnitRollerCAN)
)

# Without this light the LED shows the unit's own status colours
CONFIG_SCHEMA = light.RGB_LIGHT_SCHEMA.extend(
    {
        cv.GenerateID(CONF_OUTPUT_ID): cv.declare_id(M5UnitRollerCANLight),
        cv.GenerateID(CONF_M5_UNIT_ROLLERCAN_ID): cv.use_id(M5UnitRollerCAN),
    }
)


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_OUTPUT_ID])
    await light.register_light(var, config)
    await cg.register_parented(var, config[CONF_M5_UNIT_ROLLERCAN_ID])
