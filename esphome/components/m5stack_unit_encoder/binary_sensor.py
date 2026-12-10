import esphome.codegen as cg
from esphome.components import binary_sensor
import esphome.config_validation as cv
from esphome.types import ConfigType

from . import CONF_M5STACK_UNIT_ENCODER_ID, M5StackUnitEncoder, m5stack_unit_encoder_ns

DEPENDENCIES = ["m5stack_unit_encoder"]

M5StackUnitEncoderButton = m5stack_unit_encoder_ns.class_(
    "M5StackUnitEncoderButton",
    binary_sensor.BinarySensor,
    cg.PollingComponent,
)

CONFIG_SCHEMA = (
    binary_sensor.binary_sensor_schema(
        M5StackUnitEncoderButton, icon="mdi:gesture-tap-button"
    )
    .extend(
        {
            cv.GenerateID(CONF_M5STACK_UNIT_ENCODER_ID): cv.use_id(M5StackUnitEncoder),
        }
    )
    .extend(cv.polling_component_schema("100ms"))
)


async def to_code(config: ConfigType) -> None:
    var = await binary_sensor.new_binary_sensor(config)
    await cg.register_component(var, config)
    await cg.register_parented(var, config[CONF_M5STACK_UNIT_ENCODER_ID])
