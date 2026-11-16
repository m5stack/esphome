"""Material Design 3 tokens for the `md3_*` LVGL widgets.

The component emits no code of its own. `md3:` carries the design tokens
(colour roles and font faces); the widget modules in this package turn them
into LVGL styles and register themselves as LVGL widget types, so they can be
used under `lvgl: widgets:` exactly like a built-in widget.

The block is also what makes the widgets available: ESPHome only imports a
component module when the config mentions it, and importing this package is
what registers the widget types.
"""

import esphome.config_validation as cv
from esphome.core import CORE

from ..lvgl import lv_validation as lvalid

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["lvgl"]

DOMAIN = "md3"

# Colour roles — the subset used by the widgets implemented so far.
CONF_PRIMARY = "primary"
CONF_ON_PRIMARY = "on_primary"
CONF_PRIMARY_CONTAINER = "primary_container"
CONF_ON_PRIMARY_CONTAINER = "on_primary_container"
CONF_SECONDARY_CONTAINER = "secondary_container"
CONF_ON_SECONDARY_CONTAINER = "on_secondary_container"
CONF_SURFACE = "surface"
CONF_SURFACE_CONTAINER = "surface_container"
CONF_SURFACE_CONTAINER_LOW = "surface_container_low"
CONF_SURFACE_CONTAINER_HIGH = "surface_container_high"
CONF_SURFACE_CONTAINER_HIGHEST = "surface_container_highest"
CONF_ON_SURFACE = "on_surface"
CONF_ON_SURFACE_VARIANT = "on_surface_variant"
CONF_OUTLINE = "outline"
CONF_OUTLINE_VARIANT = "outline_variant"
CONF_SHADOW = "shadow"

# Font faces — optional, a widget leaves the face untouched when it is unset.
CONF_FONT_LABEL_LARGE = "font_label_large"  # 14sp / 500
CONF_FONT_LABEL_MEDIUM = "font_label_medium"  # 12sp / 500
CONF_FONT_ICON_18 = "font_icon_18"
CONF_FONT_ICON = "font_icon"  # 24dp

# Material 3 baseline light scheme (https://m3.material.io/styles/color/roles)
_BASE_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_PRIMARY, default=0x6750A4): lvalid.lv_color,
        cv.Optional(CONF_ON_PRIMARY, default=0xFFFFFF): lvalid.lv_color,
        cv.Optional(CONF_PRIMARY_CONTAINER, default=0xEADDFF): lvalid.lv_color,
        cv.Optional(CONF_ON_PRIMARY_CONTAINER, default=0x22005D): lvalid.lv_color,
        cv.Optional(CONF_SECONDARY_CONTAINER, default=0xE8DEF8): lvalid.lv_color,
        cv.Optional(CONF_ON_SECONDARY_CONTAINER, default=0x1D192B): lvalid.lv_color,
        cv.Optional(CONF_SURFACE, default=0xFFFBFF): lvalid.lv_color,
        cv.Optional(CONF_SURFACE_CONTAINER, default=0xF3EDF7): lvalid.lv_color,
        cv.Optional(CONF_SURFACE_CONTAINER_LOW, default=0xF7F2FA): lvalid.lv_color,
        cv.Optional(CONF_SURFACE_CONTAINER_HIGH, default=0xECE6F0): lvalid.lv_color,
        cv.Optional(CONF_SURFACE_CONTAINER_HIGHEST, default=0xE6E0E9): lvalid.lv_color,
        cv.Optional(CONF_ON_SURFACE, default=0x1D1B20): lvalid.lv_color,
        cv.Optional(CONF_ON_SURFACE_VARIANT, default=0x49454F): lvalid.lv_color,
        cv.Optional(CONF_OUTLINE, default=0x79747E): lvalid.lv_color,
        cv.Optional(CONF_OUTLINE_VARIANT, default=0xCAC4D0): lvalid.lv_color,
        cv.Optional(CONF_SHADOW, default=0x000000): lvalid.lv_color,
        cv.Optional(CONF_FONT_LABEL_LARGE): lvalid.lv_font,
        cv.Optional(CONF_FONT_LABEL_MEDIUM): lvalid.lv_font,
        cv.Optional(CONF_FONT_ICON_18): lvalid.lv_font,
        cv.Optional(CONF_FONT_ICON): lvalid.lv_font,
    }
)


def _store_tokens(config: dict) -> dict:
    CORE.data[DOMAIN] = config
    return config


CONFIG_SCHEMA = cv.All(_BASE_SCHEMA, _store_tokens)


def get_tokens() -> dict:
    """Return the validated `md3:` tokens."""

    return CORE.data[DOMAIN]


# Importing the widget modules registers them with the LVGL component. They
# import from this module, so the import has to stay below the schema.
# pylint: disable=wrong-import-position
from . import (  # noqa: E402
    button as _button,  # noqa: F401
    nav_rail as _nav_rail,  # noqa: F401
)
# pylint: enable=wrong-import-position
