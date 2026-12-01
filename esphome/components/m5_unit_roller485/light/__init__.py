import esphome.codegen as cg
from esphome.components import light
import esphome.config_validation as cv
from esphome.const import CONF_OUTPUT_ID
from esphome.types import ConfigType

from .. import CONF_M5_UNIT_ROLLER485_ID, M5UnitRoller485, m5_unit_roller485_ns

DEPENDENCIES = ["m5_unit_roller485"]

M5UnitRoller485Light = m5_unit_roller485_ns.class_(
    "M5UnitRoller485Light", light.LightOutput, cg.Parented.template(M5UnitRoller485)
)

# Without this light the LED shows the unit's own status colours
CONFIG_SCHEMA = light.RGB_LIGHT_SCHEMA.extend(
    {
        cv.GenerateID(CONF_OUTPUT_ID): cv.declare_id(M5UnitRoller485Light),
        cv.GenerateID(CONF_M5_UNIT_ROLLER485_ID): cv.use_id(M5UnitRoller485),
    }
)


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_OUTPUT_ID])
    await light.register_light(var, config)
    await cg.register_parented(var, config[CONF_M5_UNIT_ROLLER485_ID])
