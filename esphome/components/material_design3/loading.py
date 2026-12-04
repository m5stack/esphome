"""`md3_loading_indicator` — a Material 3 circular progress indicator.

    - md3_loading_indicator:
        id: busy
        size: medium

M3 draws the indeterminate indicator as a stroke arc that sweeps while it
rotates; LVGL's spinner is exactly that, so this widget supplies the M3 metrics
and colours and leaves the animation to LVGL:

* small 24dp / 3dp stroke, medium 40dp / 4dp stroke, large 56dp / 4dp stroke
* the arc is the `primary` role

`visible: false` starts it hidden, for an indicator that is switched on for the
duration of an action:

    lvgl.obj.update:
      id: busy
      hidden: false
"""

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_SIZE, CONF_VISIBLE
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import CONF_INDICATOR, CONF_MAIN, add_lv_use
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.spinner import spinner_spec
from . import CONF_ON_SURFACE, CONF_PRIMARY, get_tokens
from .helpers import (
    add_style,
    disable_default_theme,
    drop_none,
    focus_enabled,
    focus_ring,
    strip_theme,
    style,
)

CONF_MD3_LOADING_INDICATOR = "md3_loading_indicator"

SMALL = "small"
MEDIUM = "medium"
LARGE = "large"

# size -> (diameter, stroke width)
METRICS = {
    SMALL: (24, 3),
    MEDIUM: (40, 4),
    LARGE: (56, 4),
}

MD3_LOADING_INDICATOR_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_SIZE, default=MEDIUM): cv.one_of(*METRICS, lower=True),
        cv.Optional(CONF_VISIBLE, default=True): cv.boolean,
    }
)


def _arc_props(tokens: dict, size: str) -> dict:
    diameter, stroke = METRICS[size]
    return drop_none(
        {
            "width": diameter,
            "height": diameter,
            # the container is invisible: only the arc is drawn
            "bg_opa": 0.0,
            "border_width": 0,
            "pad_all": 0,
            "arc_width": stroke,
            "arc_rounded": True,
            "arc_color": tokens[CONF_PRIMARY],
            "arc_opa": 1.0,
        }
    )


class Md3LoadingIndicatorType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_LOADING_INDICATOR,
            spinner_spec.w_type,
            (CONF_MAIN, CONF_INDICATOR),
            MD3_LOADING_INDICATOR_SCHEMA,
            lv_name="spinner",
            # to_code only sets the initial visibility
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("spinner", "arc")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        size = config[CONF_SIZE]
        add_lv_use("spinner", "arc")

        strip_theme(var)
        disable_default_theme(var)
        add_style(
            var, await style(f"md3_loading_{size}", _arc_props(tokens, size)).get_var()
        )

        if focus_enabled(tokens):
            focus = focus_ring(tokens[CONF_ON_SURFACE])
            for state in ("FOCUSED", "FOCUS_KEY"):
                add_style(
                    var,
                    await style(f"md3_loading_{size}_focus", focus).get_var(),
                    f"LV_STATE_{state}",
                )

    async def to_code(self, w, config: dict) -> None:
        # `visible:` is a creation-only option; update actions carry the common
        # `hidden` flag instead (and run to_code on ESPHome 2026.10).
        if config.get(CONF_VISIBLE, True) is False:
            cg.add(RawStatement(f"lv_obj_add_flag({w.obj}, LV_OBJ_FLAG_HIDDEN);"))


md3_loading_indicator_spec = Md3LoadingIndicatorType()
