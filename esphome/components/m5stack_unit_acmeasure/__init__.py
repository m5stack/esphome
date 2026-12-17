import esphome.codegen as cg
from esphome.components import i2c, sensor
import esphome.config_validation as cv
from esphome.const import (
    CONF_APPARENT_POWER,
    CONF_CURRENT,
    CONF_ENERGY,
    CONF_POWER,
    CONF_POWER_FACTOR,
    CONF_VOLTAGE,
    UNIT_PERCENT,
)
from esphome.types import ConfigType

CODEOWNERS = ["@Jasionf", "@m5stack"]
DEPENDENCIES = ["i2c"]
AUTO_LOAD = ["sensor"]
DOMAIN = "m5stack_unit_acmeasure"
MULTI_CONF = True

m5stack_unit_acmeasure_ns = cg.esphome_ns.namespace("m5stack_unit_acmeasure")
M5StackUnitACMeasure = m5stack_unit_acmeasure_ns.class_(
    "M5StackUnitACMeasure", i2c.I2CDevice, cg.PollingComponent
)

CONFIG_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(M5StackUnitACMeasure),
            cv.Optional(CONF_VOLTAGE): sensor.sensor_schema(
                kind=sensor.VOLTAGE, accuracy_decimals=2
            ),
            cv.Optional(CONF_CURRENT): sensor.sensor_schema(
                kind=sensor.CURRENT, accuracy_decimals=2
            ),
            cv.Optional(CONF_POWER): sensor.sensor_schema(
                kind=sensor.POWER, accuracy_decimals=2
            ),
            cv.Optional(CONF_APPARENT_POWER): sensor.sensor_schema(
                kind=sensor.APPARENT_POWER, accuracy_decimals=2
            ),
            cv.Optional(CONF_POWER_FACTOR): sensor.sensor_schema(
                kind=sensor.POWER_FACTOR,
                unit_of_measurement=UNIT_PERCENT,
                accuracy_decimals=2,
                icon="mdi:angle-acute",
            ),
            cv.Optional(CONF_ENERGY): sensor.sensor_schema(
                kind=sensor.ENERGY_KWH, accuracy_decimals=2
            ),
        }
    )
    .extend(cv.polling_component_schema("2s"))
    .extend(i2c.i2c_device_schema(0x42))
)


async def to_code(config: ConfigType) -> None:
    var = await i2c.new_i2c_component(config)

    for key, setter in (
        (CONF_VOLTAGE, var.set_voltage_sensor),
        (CONF_CURRENT, var.set_current_sensor),
        (CONF_POWER, var.set_power_sensor),
        (CONF_APPARENT_POWER, var.set_apparent_power_sensor),
        (CONF_POWER_FACTOR, var.set_power_factor_sensor),
        (CONF_ENERGY, var.set_energy_sensor),
    ):
        if key in config:
            sens = await sensor.new_sensor(config[key])
            cg.add(setter(sens))
