import esphome.codegen as cg
from esphome.components import i2c, sensor
import esphome.config_validation as cv
from esphome.const import (
    CONF_CHANNEL,
    CONF_UNIT_OF_MEASUREMENT,
    DEVICE_CLASS_TEMPERATURE,
    ICON_THERMOMETER,
    STATE_CLASS_MEASUREMENT,
    UNIT_CELSIUS,
    UNIT_FAHRENHEIT,
)
from esphome.types import ConfigType

DEPENDENCIES = ["i2c"]

CONF_UNIT = "unit"

m5stack_module_dual_kmeter_ns = cg.esphome_ns.namespace("m5stack_module_dual_kmeter")
M5StackModuleDualKmeter = m5stack_module_dual_kmeter_ns.class_(
    "M5StackModuleDualKmeter",
    sensor.Sensor,
    cg.PollingComponent,
    i2c.I2CDevice,
)
KmeterChannel = m5stack_module_dual_kmeter_ns.enum("KmeterChannel", is_class=True)
KmeterUnit = m5stack_module_dual_kmeter_ns.enum("KmeterUnit", is_class=True)

CHANNELS = {
    "KMETER_1": KmeterChannel.KMETER_1,
    "KMETER_2": KmeterChannel.KMETER_2,
    "INTERNAL": KmeterChannel.INTERNAL,
}
UNITS = {
    "CELSIUS": KmeterUnit.CELSIUS,
    "FAHRENHEIT": KmeterUnit.FAHRENHEIT,
}


def _set_default_unit(config: ConfigType) -> ConfigType:
    if CONF_UNIT_OF_MEASUREMENT not in config:
        config[CONF_UNIT_OF_MEASUREMENT] = (
            UNIT_FAHRENHEIT if config[CONF_UNIT] == "FAHRENHEIT" else UNIT_CELSIUS
        )
    return config


CONFIG_SCHEMA = cv.All(
    sensor.sensor_schema(
        M5StackModuleDualKmeter,
        device_class=DEVICE_CLASS_TEMPERATURE,
        state_class=STATE_CLASS_MEASUREMENT,
        icon=ICON_THERMOMETER,
        accuracy_decimals=2,
    )
    .extend(
        {
            cv.Required(CONF_CHANNEL): cv.enum(CHANNELS, upper=True),
            cv.Optional(CONF_UNIT, default="CELSIUS"): cv.enum(UNITS, upper=True),
        }
    )
    .extend(cv.polling_component_schema("60s"))
    .extend(i2c.i2c_device_schema(0x11)),
    _set_default_unit,
)


async def to_code(config: ConfigType) -> None:
    var = await sensor.new_sensor(config)
    await cg.register_component(var, config)
    await i2c.register_i2c_device(var, config)
    cg.add(var.set_kmeter_unit(UNITS[config[CONF_UNIT]]))
    cg.add(var.set_kmeter_channel(CHANNELS[config[CONF_CHANNEL]]))
