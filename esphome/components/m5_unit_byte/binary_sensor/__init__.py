import esphome.codegen as cg
from esphome.components import binary_sensor
import esphome.config_validation as cv
from esphome.const import CONF_CHANNEL
from esphome.types import ConfigType

from .. import CHANNEL_COUNT, CONF_M5_UNIT_BYTE_ID, M5UnitByte, validate_unique

DEPENDENCIES = ["m5_unit_byte"]

CONFIG_SCHEMA = binary_sensor.binary_sensor_schema().extend(
    {
        cv.GenerateID(CONF_M5_UNIT_BYTE_ID): cv.use_id(M5UnitByte),
        cv.Required(CONF_CHANNEL): cv.int_range(min=0, max=CHANNEL_COUNT - 1),
    }
)

FINAL_VALIDATE_SCHEMA = validate_unique("binary_sensor", CONF_CHANNEL)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_M5_UNIT_BYTE_ID])
    var = await binary_sensor.new_binary_sensor(config)
    cg.add(hub.set_channel_binary_sensor(config[CONF_CHANNEL], var))
