import esphome.codegen as cg
from esphome.components import select
import esphome.config_validation as cv
from esphome.const import ENTITY_CATEGORY_CONFIG

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, m5_powerhub_ns

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]


CONF_USB_MODE = "usb_mode"
ICON_USB_PORT = "mdi:usb-port"

USBModeSelect = m5_powerhub_ns.class_("USBModeSelect", select.Select)

OPTIONS = ["Default", "Host for USB-A", "Host for USB-C"]


CONFIG_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_USB_MODE): select.select_schema(
            USBModeSelect, icon=ICON_USB_PORT, entity_category=ENTITY_CATEGORY_CONFIG
        )
    }
).extend(BASE_SCHEMA)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_M5_POWERHUB_ID])
    await select.sub_selects(config, parent=hub)(
        CONF_USB_MODE, hub.set_usb_mode, options=OPTIONS
    )
