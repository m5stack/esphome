import esphome.codegen as cg
from esphome.components import number
import esphome.config_validation as cv
from esphome.const import (
    DEVICE_CLASS_CURRENT,
    DEVICE_CLASS_VOLTAGE,
    ENTITY_CATEGORY_CONFIG,
    ICON_FLASH,
    UNIT_MILLIAMP,
    UNIT_MILLIVOLT,
)

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, m5_powerhub_ns

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]

CONF_RS485_CAN_OUTPUT_VOLTAGE = "rs485_can_output_voltage"
CONF_RS485_CAN_CURRENT_LIMIT = "rs485_can_current_limit"


RS485CANVoltageNumber = m5_powerhub_ns.class_(
    "RS485CANOutputVoltageNumber", number.Number
)
RS485CANCurrentNumber = m5_powerhub_ns.class_(
    "RS485CANOutputCurrentNumber", number.Number
)

ICON_CURRENT_DC = "mdi:current-dc"


CONFIG_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_RS485_CAN_OUTPUT_VOLTAGE): number.number_schema(
            RS485CANVoltageNumber,
            icon=ICON_FLASH,
            device_class=DEVICE_CLASS_VOLTAGE,
            unit_of_measurement=UNIT_MILLIVOLT,
            entity_category=ENTITY_CATEGORY_CONFIG,
        ),
        cv.Optional(CONF_RS485_CAN_CURRENT_LIMIT): number.number_schema(
            RS485CANCurrentNumber,
            icon=ICON_CURRENT_DC,
            device_class=DEVICE_CLASS_CURRENT,
            unit_of_measurement=UNIT_MILLIAMP,
            entity_category=ENTITY_CATEGORY_CONFIG,
        ),
    }
).extend(BASE_SCHEMA)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_M5_POWERHUB_ID])
    numbers = number.sub_numbers(config, parent=hub)
    await numbers(
        CONF_RS485_CAN_OUTPUT_VOLTAGE,
        hub.set_voltage,
        min_value=3000,
        max_value=20000,
        step=20,
    )
    await numbers(
        CONF_RS485_CAN_CURRENT_LIMIT,
        hub.set_limit,
        min_value=13,
        max_value=3304,
        step=1,
    )
