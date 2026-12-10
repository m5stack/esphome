import esphome.codegen as cg
from esphome.components import binary_sensor, i2c, sensor
import esphome.config_validation as cv
from esphome.const import (
    CONF_MOTION,
    CONF_TEMPERATURE,
    DEVICE_CLASS_EMPTY,
    DEVICE_CLASS_TEMPERATURE,
    STATE_CLASS_MEASUREMENT,
    UNIT_CELSIUS,
)
from esphome.types import ConfigType

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["i2c"]
AUTO_LOAD = ["binary_sensor", "sensor"]
DOMAIN = "sths34pf80"
MULTI_CONF = True

CONF_PRESENCE = "presence"
CONF_PRES_FLAG = "pres_flag"
CONF_MOT_FLAG = "mot_flag"
CONF_PRESENCE_THRESHOLD = "presence_threshold"
CONF_MOTION_THRESHOLD = "motion_threshold"
CONF_PRESENCE_HYSTERESIS = "presence_hysteresis"
CONF_MOTION_HYSTERESIS = "motion_hysteresis"
CONF_ODR = "odr"

sths34pf80_ns = cg.esphome_ns.namespace("sths34pf80")
STHS34PF80Component = sths34pf80_ns.class_(
    "STHS34PF80Component", i2c.I2CDevice, cg.PollingComponent
)

CONFIG_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(STHS34PF80Component),
            cv.Optional(CONF_PRESENCE): sensor.sensor_schema(
                icon="mdi:account",
                accuracy_decimals=0,
                device_class=DEVICE_CLASS_EMPTY,
                state_class=STATE_CLASS_MEASUREMENT,
            ),
            cv.Optional(CONF_MOTION): sensor.sensor_schema(
                icon="mdi:run",
                accuracy_decimals=0,
                device_class=DEVICE_CLASS_EMPTY,
                state_class=STATE_CLASS_MEASUREMENT,
            ),
            cv.Optional(CONF_TEMPERATURE): sensor.sensor_schema(
                unit_of_measurement=UNIT_CELSIUS,
                accuracy_decimals=2,
                device_class=DEVICE_CLASS_TEMPERATURE,
                state_class=STATE_CLASS_MEASUREMENT,
            ),
            cv.Optional(CONF_PRES_FLAG): binary_sensor.binary_sensor_schema(
                icon="mdi:account-check"
            ),
            cv.Optional(CONF_MOT_FLAG): binary_sensor.binary_sensor_schema(
                icon="mdi:run-fast"
            ),
            cv.Optional(CONF_PRESENCE_THRESHOLD, default=200): cv.int_range(
                min=0, max=32767
            ),
            cv.Optional(CONF_MOTION_THRESHOLD, default=200): cv.int_range(
                min=0, max=32767
            ),
            cv.Optional(CONF_PRESENCE_HYSTERESIS, default=50): cv.int_range(
                min=0, max=255
            ),
            cv.Optional(CONF_MOTION_HYSTERESIS, default=50): cv.int_range(
                min=0, max=255
            ),
            cv.Optional(CONF_ODR, default=8): cv.int_range(min=1, max=8),
        }
    )
    .extend(cv.polling_component_schema("1s"))
    .extend(i2c.i2c_device_schema(0x5A))
)


async def to_code(config: ConfigType) -> None:
    var = await i2c.new_i2c_component(config)

    for key, setter in (
        (CONF_PRESENCE, var.set_presence_sensor),
        (CONF_MOTION, var.set_motion_sensor),
        (CONF_TEMPERATURE, var.set_temperature_sensor),
    ):
        if key in config:
            cg.add(setter(await sensor.new_sensor(config[key])))

    for key, setter in (
        (CONF_PRES_FLAG, var.set_pres_flag_sensor),
        (CONF_MOT_FLAG, var.set_mot_flag_sensor),
    ):
        if key in config:
            cg.add(setter(await binary_sensor.new_binary_sensor(config[key])))

    cg.add(var.set_presence_threshold(config[CONF_PRESENCE_THRESHOLD]))
    cg.add(var.set_motion_threshold(config[CONF_MOTION_THRESHOLD]))
    cg.add(var.set_presence_hysteresis(config[CONF_PRESENCE_HYSTERESIS]))
    cg.add(var.set_motion_hysteresis(config[CONF_MOTION_HYSTERESIS]))
    cg.add(var.set_odr(config[CONF_ODR]))
