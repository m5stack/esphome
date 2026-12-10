import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv
from esphome.const import (
    CONF_MAX_TEMPERATURE,
    CONF_MIN_TEMPERATURE,
    DEVICE_CLASS_TEMPERATURE,
    STATE_CLASS_MEASUREMENT,
    UNIT_CELSIUS,
)
from esphome.types import ConfigType

from . import CONF_MLX90640_ID, MLX90640Component

DEPENDENCIES = ["mlx90640"]

CONF_AMBIENT_TEMPERATURE = "ambient_temperature"
CONF_AVERAGE_TEMPERATURE = "average_temperature"


def _temperature_schema() -> cv.Schema:
    return sensor.sensor_schema(
        unit_of_measurement=UNIT_CELSIUS,
        accuracy_decimals=1,
        device_class=DEVICE_CLASS_TEMPERATURE,
        state_class=STATE_CLASS_MEASUREMENT,
    )


CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_MLX90640_ID): cv.use_id(MLX90640Component),
        cv.Optional(CONF_MIN_TEMPERATURE): _temperature_schema(),
        cv.Optional(CONF_MAX_TEMPERATURE): _temperature_schema(),
        cv.Optional(CONF_AVERAGE_TEMPERATURE): _temperature_schema(),
        cv.Optional(CONF_AMBIENT_TEMPERATURE): _temperature_schema(),
    }
)


async def to_code(config: ConfigType) -> None:
    hub = await cg.get_variable(config[CONF_MLX90640_ID])
    sensors = sensor.sub_sensors(config)
    await sensors(CONF_MIN_TEMPERATURE, hub.set_min_temperature_sensor)
    await sensors(CONF_MAX_TEMPERATURE, hub.set_max_temperature_sensor)
    await sensors(CONF_AVERAGE_TEMPERATURE, hub.set_average_temperature_sensor)
    await sensors(CONF_AMBIENT_TEMPERATURE, hub.set_ambient_temperature_sensor)
