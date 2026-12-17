from esphome.automation import parent_ref
import esphome.codegen as cg
from esphome.components import select
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, USB_PUBLISHER

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]


CONF_USB_MODE = "usb_mode"
ICON_USB_PORT = "mdi:usb-port"


OPTIONS = ["Default", "Host for USB-A", "Host for USB-C"]


CONFIG_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_USB_MODE): select.select_schema(
            select.ApplySelect,
            icon=ICON_USB_PORT,
            entity_category=ENTITY_CATEGORY_CONFIG,
        )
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
