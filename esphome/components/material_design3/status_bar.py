r"""`md3_status_bar` — the device status strip above the app bar.

A 28dp row on the surface for the things a phone puts in its status bar: the
time on the left, then Wi-Fi, battery and notification state on the right. The
`widgets:` are ordinary widgets laid out in a space-between row, so the content
is whatever the device actually has:

    - md3_status_bar:
        widgets:
          - label: {text: "16:10"}
          - obj:
              layout: {type: flex, flex_flow: row, ...}
              widgets:
                - label: {text: "\\U000F05A9"}   # mdi:wifi
                - label: {text: "82 %"}

The bar is fixed above the scrolling body: it is a child of the app bar column,
not of the body, so it stays put while the page scrolls.
"""

from ..lvgl.defines import (
    CONF_FLEX_ALIGN_CROSS,
    CONF_FLEX_ALIGN_MAIN,
    CONF_FLEX_ALIGN_TRACK,
    CONF_FLEX_FLOW,
    CONF_MAIN,
    CONF_PAD_ROW,
    TYPE_FLEX,
    add_lv_use,
)
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.obj import obj_spec
from . import CONF_FONT_LABEL_MEDIUM, CONF_ON_SURFACE_VARIANT, CONF_SURFACE, get_tokens
from .helpers import (
    add_style,
    apply_layout,
    disable_default_theme,
    drop_none,
    strip_theme,
    style,
)

CONF_MD3_STATUS_BAR = "md3_status_bar"

HEIGHT = 28
SIDE_PAD = 16

STATUS_ROW = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_SPACE_BETWEEN",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
    CONF_PAD_ROW: 0,
}

MD3_STATUS_BAR_SCHEMA = {}


class Md3StatusBarType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_STATUS_BAR,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_STATUS_BAR_SCHEMA,
            lv_name="obj",
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("obj", "label")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        add_lv_use("label", TYPE_FLEX)
        strip_theme(var)
        disable_default_theme(var)
        add_style(
            var,
            await style(
                "md3_status_bar",
                drop_none(
                    {
                        "width": "lv_pct(100)",
                        "height": HEIGHT,
                        "radius": 0,
                        "border_width": 0,
                        "shadow_width": 0,
                        "pad_left": SIDE_PAD,
                        "pad_right": SIDE_PAD,
                        "pad_top": 0,
                        "pad_bottom": 0,
                        "bg_color": tokens[CONF_SURFACE],
                        "bg_opa": 1.0,
                        "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                        "text_font": tokens.get(CONF_FONT_LABEL_MEDIUM),
                    }
                ),
            ).get_var(),
        )
        apply_layout(var, dict(STATUS_ROW))


md3_status_bar_spec = Md3StatusBarType()
