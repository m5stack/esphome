import esphome.codegen as cg
from esphome.components import i2c
import esphome.config_validation as cv

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["i2c"]
DOMAIN = "m5_powerhub"
CONF_M5_POWERHUB_ID = "m5_powerhub_id"

m5_powerhub_ns = cg.esphome_ns.namespace("m5_powerhub")
PowerHub = m5_powerhub_ns.class_("PowerHub", cg.PollingComponent, i2c.I2CDevice)


BASE_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_M5_POWERHUB_ID): cv.use_id(PowerHub),
    }
)

CONFIG_SCHEMA = (
    cv.Schema({cv.GenerateID(): cv.declare_id(PowerHub)})
    .extend(i2c.i2c_device_schema(0x50))  # Default STM32 address
    .extend(cv.polling_component_schema("10s"))
)


async def to_code(config):
    await i2c.new_i2c_component(config)


MeterRegisters = m5_powerhub_ns.class_("MeterRegisters")
StatusRegisters = m5_powerhub_ns.class_("StatusRegisters")
METER_PUBLISHER = cg.HubFunction(
    "meter",
    cg.void,
    [(MeterRegisters.const_ref(), "meters")],
    define="USE_M5_POWERHUB_METER_PUBLISHER",
)
STATUS_PUBLISHER = cg.HubFunction(
    "status",
    cg.void,
    [(StatusRegisters.const_ref(), "status")],
    define="USE_M5_POWERHUB_STATUS_PUBLISHER",
)
BUTTON_PUBLISHER = cg.HubFunction(
    "button",
    cg.void,
    [(cg.bool_, "pressed")],
    define="USE_M5_POWERHUB_BUTTON_PUBLISHER",
)
OUTPUT_PUBLISHER = cg.HubFunction(
    "output",
    cg.void,
    [(cg.uint16, "voltage"), (cg.uint16, "limit")],
    define="USE_M5_POWERHUB_OUTPUT_PUBLISHER",
)
DIRECTION_PUBLISHER = cg.HubFunction(
    "direction",
    cg.void,
    [(cg.size_t, "direction")],
    define="USE_M5_POWERHUB_DIRECTION_PUBLISHER",
)
USB_PUBLISHER = cg.HubFunction(
    "usb", cg.void, [(cg.size_t, "mode")], define="USE_M5_POWERHUB_USB_PUBLISHER"
)
RESTORE_SWITCHES = cg.HubFunction(
    "restore_switches", cg.void, [], define="USE_M5_POWERHUB_SWITCHES"
)
