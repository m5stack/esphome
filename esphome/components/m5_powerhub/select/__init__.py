from esphome.automation import parent_ref
import esphome.codegen as cg
from esphome.components import select
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, DIRECTION_PUBLISHER, USB_PUBLISHER

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]


CONF_RS485_CAN_DIRECTION = "rs485_can_direction"
CONF_USB_MODE = "usb_mode"
ICON_USB_PORT = "mdi:usb-port"


OPTIONS = ["Default", "Host for USB-A", "Host for USB-C"]


CONFIG_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_RS485_CAN_DIRECTION): select.select_schema(
            select.ApplySelect,
            entity_category=ENTITY_CATEGORY_CONFIG,
        ),
        cv.Optional(CONF_USB_MODE): select.select_schema(
            select.ApplySelect,
            icon=ICON_USB_PORT,
            entity_category=ENTITY_CATEGORY_CONFIG,
        ),
    }
).extend(BASE_SCHEMA)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_M5_POWERHUB_ID])
    selects = select.sub_selects(config, parent=hub)
    if (
        var := await selects(
            CONF_USB_MODE,
            None,
            options=OPTIONS,
            apply="set_byte(0x10, index)",
            publish="on_success",
        )
    ) is not None:
        USB_PUBLISHER.add(
            hub, parent_ref(var).publish_state(USB_PUBLISHER.param("mode"))
        )
    if (
        var := await selects(
            CONF_RS485_CAN_DIRECTION,
            None,
            options=["Input", "Output"],
            apply="configure_output(m5_powerhub::PowerHub::Setting::DIRECTION, index)",
        )
    ) is not None:
        DIRECTION_PUBLISHER.add(
            hub, parent_ref(var).publish_state(DIRECTION_PUBLISHER.param("direction"))
        )
