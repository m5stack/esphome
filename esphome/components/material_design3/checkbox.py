"""`md3_checkbox` — a Material 3 checkbox.

    - md3_checkbox:
        id: notify
        text: "Enable notifications"
        state: {checked: true}
        on_value: [...]

The widget *is* an LVGL checkbox, so `text`, `on_value`, `state: {checked: …}`
and the common object properties work exactly as they do for `checkbox:`. The
M3 skin is:

* 18dp square, 2dp radius, 2dp on-surface-variant outline when unchecked
* primary container and an on-primary check mark when checked
* 40dp minimum touch target, body-large label, 12dp indicator/label gap
* hover/pressed state layers on the indicator, error-free focus ring

The check glyph is LVGL's `LV_SYMBOL_OK`, so the indicator needs a font that
contains it: the default LVGL face (which every display has) is used for the
indicator part regardless of the label face.
"""

import esphome.codegen as cg
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import CONF_INDICATOR, CONF_MAIN, add_lv_use
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.checkbox import checkbox_spec
from . import (
    CONF_ON_PRIMARY,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_PRIMARY,
    get_tokens,
    motion,
)
from .helpers import (
    add_style,
    blend,
    clear_touch_hover,
    disable_default_theme,
    focus_enabled,
    focus_ring,
    strip_theme,
    style,
)
from .typography import font

CONF_MD3_CHECKBOX = "md3_checkbox"

INDICATOR_SIZE = 18
INDICATOR_RADIUS = 2
INDICATOR_BORDER = 2
LABEL_GAP = 12
MIN_HEIGHT = 40
STATE_LAYERS = {"hovered": 0.08, "pressed": 0.10}

# The indicator font is set through a raw statement: LVGL's check glyph lives
# in LV_FONT_DEFAULT, which is not a YAML font id and so cannot go through the
# normal text_font validator.


async def _indicator_style(tokens: dict, checked: bool):
    props = {
        "width": INDICATOR_SIZE,
        "height": INDICATOR_SIZE,
        "radius": INDICATOR_RADIUS,
        "border_width": INDICATOR_BORDER,
        "border_color": tokens[CONF_ON_SURFACE_VARIANT],
        "border_opa": 1.0,
        "text_color": tokens[CONF_ON_PRIMARY],
        # The tick is always present as a background image; the transition
        # fades it between 0 and 1 instead of switching it on.
        "bg_image_opa": 1.0 if checked else 0.0,
    }
    if checked:
        props.update(
            bg_color=tokens[CONF_PRIMARY],
            bg_opa=1.0,
            border_width=0,
        )
    else:
        props.update(bg_opa=0.0)
    style_obj = style(f"md3_checkbox_indicator{'_checked' if checked else ''}", props)
    var = await style_obj.get_var()
    # LVGL 9 draws the checkbox tick as the indicator's background image.
    cg.add(RawStatement(f"lv_style_set_text_font({var}, LV_FONT_DEFAULT);"))
    cg.add(RawStatement(f"lv_style_set_bg_image_src({var}, LV_SYMBOL_OK);"))
    cg.add(RawStatement(f"lv_style_set_bg_image_recolor({var}, lv_color_white());"))
    cg.add(RawStatement(f"lv_style_set_bg_image_recolor_opa({var}, LV_OPA_COVER);"))
    cg.add(motion.add_state_transition(var))
    return var


class Md3CheckboxType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_CHECKBOX,
            checkbox_spec.w_type,
            (CONF_MAIN, CONF_INDICATOR),
            checkbox_spec.schema,
            lv_name="checkbox",
            modify_schema=checkbox_spec.modify_schema,
        )

    def get_uses(self) -> tuple:
        return ("checkbox",)

    async def to_code(self, w, config: dict) -> None:
        await checkbox_spec.to_code(w, config)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        add_lv_use("checkbox")
        strip_theme(var)
        disable_default_theme(var)

        add_style(
            var,
            await style(
                "md3_checkbox",
                {
                    "height": "LV_SIZE_CONTENT",
                    "min_height": MIN_HEIGHT,
                    "pad_all": 8,
                    "pad_column": LABEL_GAP,
                    "radius": 0,
                    "border_width": 0,
                    "shadow_width": 0,
                    "bg_opa": 0.0,
                    "text_color": tokens[CONF_ON_SURFACE],
                    "text_font": font(tokens, "body_large"),
                },
            ).get_var(),
        )
        indicator_off = await _indicator_style(tokens, False)
        indicator_on = await _indicator_style(tokens, True)
        add_style(var, indicator_off, "LV_PART_INDICATOR")
        add_style(var, indicator_on, "LV_PART_INDICATOR | LV_STATE_CHECKED")

        # M3 state layers sit on the indicator. The unchecked indicator is
        # transparent, so the layer can composite directly; checked fills are
        # pre-blended because LVGL cannot stack two fills.
        for state, alpha in STATE_LAYERS.items():
            layer_off = await style(
                f"md3_checkbox_{state}",
                {"bg_color": tokens[CONF_ON_SURFACE], "bg_opa": alpha},
            ).get_var()
            cg.add(motion.add_state_transition(layer_off))
            add_style(
                var,
                layer_off,
                f"LV_PART_INDICATOR | LV_STATE_{state.upper()}",
            )
            layer_on = await style(
                f"md3_checkbox_{state}_checked",
                {
                    "bg_color": blend(
                        tokens[CONF_PRIMARY], tokens[CONF_ON_PRIMARY], alpha
                    ),
                    "bg_opa": 1.0,
                },
            ).get_var()
            cg.add(motion.add_state_transition(layer_on))
            add_style(
                var,
                layer_on,
                f"LV_PART_INDICATOR | LV_STATE_{state.upper()} | LV_STATE_CHECKED",
            )
        clear_touch_hover(var)

        add_style(
            var,
            await style(
                "md3_checkbox_disabled",
                {"text_color": tokens[CONF_ON_SURFACE], "text_opa": 0.38},
            ).get_var(),
            "LV_STATE_DISABLED",
        )
        add_style(
            var,
            await style(
                "md3_checkbox_disabled_indicator",
                {
                    "bg_color": tokens[CONF_ON_SURFACE],
                    "bg_opa": 0.0,
                    "border_color": tokens[CONF_ON_SURFACE],
                    "border_opa": 0.38,
                },
            ).get_var(),
            "LV_PART_INDICATOR | LV_STATE_DISABLED",
        )
        add_style(
            var,
            await style(
                "md3_checkbox_disabled_checked",
                {
                    "bg_color": tokens[CONF_ON_SURFACE],
                    "bg_opa": 0.12,
                    "border_width": 0,
                    "text_opa": 0.38,
                },
            ).get_var(),
            "LV_PART_INDICATOR | LV_STATE_DISABLED | LV_STATE_CHECKED",
        )

        if focus_enabled(tokens):
            ring = focus_ring(tokens[CONF_ON_SURFACE])
            for state in ("FOCUSED", "FOCUS_KEY"):
                add_style(
                    var,
                    await style("md3_checkbox_focus", ring).get_var(),
                    f"LV_PART_INDICATOR | LV_STATE_{state}",
                )


md3_checkbox_spec = Md3CheckboxType()
