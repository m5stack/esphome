"""Shared chrome for Material 3 text fields and selects.

`md3_text_field` (a textarea) and `md3_select` (a dropdown) share the same
outlined/filled container, the same 16dp content inset and the same floating
label. Only the trailing element differs (a chevron for the select, the native
textarea cursor for the field), so the chrome lives here.
"""

import esphome.codegen as cg
from esphome.cpp_generator import MockObj, RawStatement

from . import (
    CONF_ERROR,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE,
    CONF_SURFACE,
    CONF_SURFACE_CONTAINER_HIGHEST,
)
from .dpi import dp
from .typography import font

OUTLINED = "outlined"
FILLED = "filled"
VARIANTS = (OUTLINED, FILLED)

HEIGHT = 56
RADIUS = 4
PAD_TOP = 20
# A filled field keeps the label inside the container, so it needs a little
# more room above the value than the outlined variant.
FILLED_PAD_TOP = 24
PAD_BOTTOM = 4
FILLED_PAD_BOTTOM = 2
# How far the floating label sticks out above the field box.
LABEL_OVERFLOW = 12
# `align` positions inside the field's *padded* content box, so both offsets
# are given relative to that box: the label text lines up with the value on the
# 16dp inset and sits centred on the outline.
LABEL_Y = {OUTLINED: -(PAD_TOP + 1 + 6), FILLED: -(FILLED_PAD_TOP - 6)}
LABEL_X = {OUTLINED: -5, FILLED: -4}
INSET = 16


def field_props(
    variant: str,
    tokens: dict,
    font_role: str = "body_medium",
    pad_right: int = INSET,
) -> dict:
    """Return the container style of an outlined or filled field."""

    props = {
        "height": HEIGHT,
        "width": "lv_pct(100)",
        "radius": RADIUS,
        "pad_left": INSET,
        "pad_right": pad_right,
        "pad_top": FILLED_PAD_TOP if variant == FILLED else PAD_TOP,
        "pad_bottom": FILLED_PAD_BOTTOM if variant == FILLED else PAD_BOTTOM,
        "text_color": tokens[CONF_ON_SURFACE],
        "text_font": font(tokens, font_role, "body_medium"),
        "shadow_width": 0,
    }
    if variant == FILLED:
        props.update(
            bg_color=tokens[CONF_SURFACE_CONTAINER_HIGHEST],
            bg_opa=1.0,
            border_width=0,
        )
    else:
        props.update(
            bg_opa=0.0,
            border_width=1,
            border_color=tokens[CONF_OUTLINE],
            border_opa=1.0,
        )
    return props


def label_props(variant: str, text: str, tokens: dict) -> dict:
    """Return the floating-label style, including the outline notch."""

    props = {
        "text": text,
        "align": "TOP_LEFT",
        "x": LABEL_X[variant],
        "y": LABEL_Y[variant],
        "text_color": tokens[CONF_ON_SURFACE_VARIANT],
        "text_font": font(tokens, "label_medium"),
    }
    if variant == OUTLINED:
        props.update(
            bg_color=tokens[CONF_SURFACE],
            bg_opa=1.0,
            pad_left=4,
            pad_right=4,
            pad_top=0,
            pad_bottom=0,
        )
    return props


def resting_label_props(text: str, tokens: dict) -> dict:
    """The unfocused label sits inside the field, in the value position."""

    return {
        "text": text,
        "align": "LEFT_MID",
        "x": 0,
        "y": 0,
        "pad_all": 0,
        "text_color": tokens[CONF_ON_SURFACE_VARIANT],
        "text_font": font(tokens, "body_large"),
        "clickable": False,
    }


def error_props(variant: str, tokens: dict) -> dict:
    """M3 error state: an error-coloured outline / active indicator."""

    props = {"border_color": tokens[CONF_ERROR], "border_opa": 1.0}
    if variant == FILLED:
        props.update(border_side="bottom", border_width=1)
    else:
        props.update(border_width=1)
    return props


def error_label_props(tokens: dict) -> dict:
    return {"text_color": tokens[CONF_ERROR]}


def add_ext_draw(obj: MockObj, size: int = LABEL_OVERFLOW) -> None:
    """Reserve the space the floating label is drawn in outside the field.

    `overflow_visible` only lets children draw outside by the object's *ext
    draw size*. The event form works on LVGL 9.5 (ESPHome 2026.10), which has no
    `lv_obj_set_ext_draw_size` setter, and on 9.6.
    """

    cg.add(
        RawStatement(
            f"""lv_obj_add_event_cb({obj}, [](lv_event_t * e) {{
  lv_event_set_ext_draw_size(e, {dp(size)});
}}, LV_EVENT_REFR_EXT_DRAW_SIZE, nullptr);"""
        )
    )
