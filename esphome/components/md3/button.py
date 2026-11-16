"""`md3_button` — a Material 3 button.

One YAML widget expands to the button, its optional 18dp icon and its label,
with the M3 state layers (hover 8 %, press 10 %, disabled 12 %/38 %) attached
as state styles. Layout, padding and the icon/label gap follow the M3 spec:

    height 40dp, full shape (radius 20), 24dp horizontal padding,
    16dp leading padding with an icon, 8dp icon-to-label gap, label large.

    - md3_button:
        id: save
        variant: filled          # filled | tonal | elevated | outlined | text
        text: "Save"
        icon: "\U000f0415"       # optional MDI glyph
        on_click: ...
"""

import esphome.config_validation as cv
from esphome.const import CONF_ICON, CONF_ID, CONF_TEXT, CONF_TYPE, CONF_VARIANT

from ..lvgl.defines import (
    CONF_FLEX_ALIGN_CROSS,
    CONF_FLEX_ALIGN_MAIN,
    CONF_FLEX_ALIGN_TRACK,
    CONF_FLEX_FLOW,
    CONF_MAIN,
    TYPE_FLEX,
    add_lv_use,
)
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.button import lv_button_t
from ..lvgl.widgets.label import label_spec
from . import (
    CONF_FONT_ICON_18,
    CONF_FONT_LABEL_LARGE,
    CONF_ON_PRIMARY,
    CONF_ON_SECONDARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_OUTLINE,
    CONF_PRIMARY,
    CONF_SECONDARY_CONTAINER,
    CONF_SHADOW,
    CONF_SURFACE_CONTAINER_LOW,
    get_tokens,
)
from .helpers import add_style, apply_layout, blend, drop_none, make_child, style

CONF_MD3_BUTTON = "md3_button"

VARIANTS = ("filled", "tonal", "elevated", "outlined", "text")

# M3 common button metrics.
HEIGHT = 40
RADIUS = 20
PAD_HORIZONTAL = 24
PAD_HORIZONTAL_WITH_ICON = 16
PAD_HORIZONTAL_TEXT = 12
ICON_GAP = 8

# Layout options are not run through the style validators, so they are given
# here already mapped to their LVGL constants.
BUTTON_LAYOUT = {
    CONF_TYPE: "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
}

MD3_BUTTON_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_VARIANT, default="filled"): cv.one_of(*VARIANTS, lower=True),
        cv.Optional(CONF_TEXT): cv.string,
        cv.Optional(CONF_ICON): cv.string,
    }
)


def _label_colour(variant: str, tokens: dict) -> int:
    """The state layer of an M3 button is always its own label colour."""

    if variant == "filled":
        return tokens[CONF_ON_PRIMARY]
    if variant == "tonal":
        return tokens[CONF_ON_SECONDARY_CONTAINER]
    return tokens[CONF_PRIMARY]


def _variant_props(variant: str, tokens: dict, has_icon: bool) -> dict:
    props = {
        "height": HEIGHT,
        "radius": RADIUS,
        # LVGL's default theme gives buttons a grey container and a shadow;
        # every variant starts from a clean surface.
        "border_width": 0,
        "shadow_width": 0,
        "pad_top": 0,
        "pad_bottom": 0,
        "pad_left": PAD_HORIZONTAL_WITH_ICON if has_icon else PAD_HORIZONTAL,
        "pad_right": PAD_HORIZONTAL,
        "text_color": _label_colour(variant, tokens),
        "text_font": tokens.get(CONF_FONT_LABEL_LARGE),
    }
    if variant == "filled":
        props.update(bg_color=tokens[CONF_PRIMARY], bg_opa=1.0)
    elif variant == "tonal":
        props.update(bg_color=tokens[CONF_SECONDARY_CONTAINER], bg_opa=1.0)
    elif variant == "elevated":
        props.update(
            bg_color=tokens[CONF_SURFACE_CONTAINER_LOW],
            bg_opa=1.0,
            # elevation 1: 0 1 8
            drop_shadow_color=tokens[CONF_SHADOW],
            drop_shadow_opa=0.15,
            drop_shadow_radius=8,
            drop_shadow_offset_x=0,
            drop_shadow_offset_y=1,
        )
    elif variant == "outlined":
        props.update(
            bg_opa=0.0,
            border_width=1,
            border_color=tokens[CONF_OUTLINE],
            border_opa=1.0,
        )
    else:  # text
        props.update(
            bg_opa=0.0,
            pad_left=PAD_HORIZONTAL_TEXT,
            pad_right=PAD_HORIZONTAL_TEXT,
        )
    return drop_none(props)


def _container_colour(variant: str, tokens: dict):
    """The opaque container of a variant, or ``None`` when it is transparent."""

    if variant == "filled":
        return tokens[CONF_PRIMARY]
    if variant == "tonal":
        return tokens[CONF_SECONDARY_CONTAINER]
    if variant == "elevated":
        return tokens[CONF_SURFACE_CONTAINER_LOW]
    return None


def _state_props(variant: str, tokens: dict, state: str) -> dict:
    if state in ("hovered", "pressed"):
        # M3 state layer: label colour at 8 % (hover) / 10 % (pressed).
        alpha = 0.08 if state == "hovered" else 0.10
        layer = _label_colour(variant, tokens)
        base = _container_colour(variant, tokens)
        if base is None:
            # A transparent container lets a translucent overlay composite
            # exactly against whatever is behind the button.
            return {"bg_color": layer, "bg_opa": alpha}
        # LVGL cannot stack two fills inside one widget, so the layer has to
        # be pre-composited — `recolor` only tints images, it does nothing to
        # a background fill.
        return {"bg_color": blend(base, layer, alpha), "bg_opa": 1.0}
    # disabled: container on-surface 12 %, label on-surface 38 %
    props = {"text_color": tokens[CONF_ON_SURFACE], "text_opa": 0.38}
    if variant in ("filled", "tonal", "elevated"):
        props.update(
            bg_color=tokens[CONF_ON_SURFACE],
            bg_opa=0.12,
            shadow_width=0,
            drop_shadow_opa=0.0,
        )
    elif variant == "outlined":
        props.update(
            bg_opa=0.0,
            border_color=tokens[CONF_ON_SURFACE],
            border_opa=0.12,
        )
    else:
        props.update(bg_opa=0.0)
    return props


class Md3ButtonType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_BUTTON,
            lv_button_t,
            (CONF_MAIN,),
            MD3_BUTTON_SCHEMA,
            lv_name="button",
        )

    def get_uses(self) -> tuple:
        return ("label",)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        variant = config[CONF_VARIANT]
        has_icon = CONF_ICON in config
        add_lv_use("label", TYPE_FLEX)

        base = style(
            f"md3_button_{variant}{'_icon' if has_icon else ''}",
            _variant_props(variant, tokens, has_icon),
        )
        add_style(var, await base.get_var())

        # M3 state layers, added with their state selector. A state style beats
        # any state-less style, so each variant needs no YAML for pressed etc.
        for state, selector in (
            ("hovered", "LV_STATE_HOVERED"),
            ("pressed", "LV_STATE_PRESSED"),
            ("disabled", "LV_STATE_DISABLED"),
        ):
            state_style = style(
                f"md3_button_{variant}_{state}",
                _state_props(variant, tokens, state),
            )
            add_style(var, await state_style.get_var(), selector)

        layout = dict(BUTTON_LAYOUT)
        if has_icon:
            layout["pad_column"] = ICON_GAP
        apply_layout(var, layout)

        widget_id = config[CONF_ID].id
        if icon := config.get(CONF_ICON):
            await make_child(
                var,
                f"{widget_id}_icon",
                label_spec,
                drop_none(
                    {
                        CONF_TEXT: icon,
                        "text_font": tokens.get(CONF_FONT_ICON_18),
                    }
                ),
            )
        if (text := config.get(CONF_TEXT)) is not None:
            await make_child(
                var,
                f"{widget_id}_label",
                label_spec,
                {CONF_TEXT: text, "text_align": "CENTER"},
            )


md3_button_spec = Md3ButtonType()
