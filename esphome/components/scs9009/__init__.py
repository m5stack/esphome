import esphome.codegen as cg
from esphome.components import uart
import esphome.config_validation as cv
from esphome.const import CONF_ID

from .. import ftservo as ftservo

DEPENDENCIES = ["uart"]
DOMAIN = "scs9009"

CONF_SCS9009_ID = "scs9009_id"

scs9009_ns = cg.esphome_ns.namespace("scs9009")
SCS9009Component = scs9009_ns.class_("SCS9009Component", cg.Component, uart.UARTDevice)


BASE_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_SCS9009_ID): cv.use_id(SCS9009Component),
    }
)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(SCS9009Component),
    }
).extend(uart.UART_DEVICE_SCHEMA)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await uart.register_uart_device(var, config)


FINAL_VALIDATE_SCHEMA = uart.final_validate_device_schema(
    "scs9009",
    baud_rate=1000000,
    data_bits=8,
    parity="NONE",
    stop_bits=1,
)
