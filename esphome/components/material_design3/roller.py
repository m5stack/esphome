"""`md3_roller` — an M3-styled wheel picker.

    - md3_roller:
        id: intensity
        options: [Low, Medium, High]
        selected_index: 1
        visible_row_count: 3

LVGL's roller is the wheel picker Material 3 uses in time/date pickers. M3 has
no standalone "wheel" component, so this is a themed roller rather than a new
component: surface-container-highest selected row with an 8dp radius and
on-surface content, title-large entries and headline-small selected text.

`options`, `selected_index`, `selected_text`, `visible_row_count`, `mode`,
`on_value` and the update actions work as they do for `roller:`.
"""

from ..lvgl.defines import CONF_MAIN, CONF_SELECTED, add_lv_use
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.roller import roller_spec
from . import (
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_SURFACE_CONTAINER_HIGHEST,
    get_tokens,
)
from .helpers import add_style, disable_default_theme, strip_theme, style
from .typography import font

CONF_MD3_ROLLER = "md3_roller"

WIDTH = 200
HEIGHT = 120
RADIUS = 8

MD3_ROLLER_SCHEMA = roller_spec.schema


class Md3RollerType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_ROLLER,
            roller_spec.w_type,
            (CONF_MAIN, CONF_SELECTED),
            MD3_ROLLER_SCHEMA,
            lv_name="roller",
            modify_schema=roller_spec.modify_schema,
        )

    def get_uses(self) -> tuple:
        return ("roller", "label")

    async def to_code(self, w, config: dict) -> None:
        await roller_spec.to_code(w, config)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        add_lv_use("roller", "label")
        strip_theme(var)
        disable_default_theme(var)
        add_style(
            var,
            await style(
                "md3_roller",
                {
                    "width": WIDTH,
                    "height": HEIGHT,
                    "radius": 0,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_all": 0,
                    "bg_opa": 0.0,
                    "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                    "text_font": font(tokens, "title_large"),
                    "text_align": "CENTER",
                },
            ).get_var(),
        )
        add_style(
            var,
            await style(
                "md3_roller_selected",
                {
                    "radius": RADIUS,
                    "bg_color": tokens[CONF_SURFACE_CONTAINER_HIGHEST],
                    "bg_opa": 1.0,
                    "text_color": tokens[CONF_ON_SURFACE],
                    "text_font": font(tokens, "headline_small"),
                },
            ).get_var(),
            "LV_PART_SELECTED",
        )


md3_roller_spec = Md3RollerType()
