"""`md3_button` and `md3_icon_button` — Material 3 buttons.

One YAML widget expands to the button, its optional icon and its label, with the
M3 state layers (hover 8 %, press 10 %, disabled 12 %/38 %) attached as state
styles. Layout, padding and the icon/label gap follow the M3 spec:

    height 40dp, full shape (radius 20), 24dp horizontal padding,
    16dp leading padding with an icon, 8dp icon-to-label gap, label large.

    - md3_button:
        id: save
        variant: filled          # filled | tonal | elevated | outlined | text
        text: "Save"
        icon: "mdi:plus"       # optional MDI glyph
        on_click: ...

`md3_icon_button` is the icon-only counterpart, used by `md3_app_bar` for its
leading button and actions:

    - md3_icon_button:
        variant: standard        # standard | filled | tonal | outlined
        icon: "mdi:menu"
        on_click: ...
"""

import esphome.codegen as cg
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
from ..lvgl.lvcode import lv
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.button import lv_button_t
from ..lvgl.widgets.label import label_spec
from . import (
    CONF_FONT_ICON,
    CONF_FONT_ICON_18,
    CONF_ON_PRIMARY,
    CONF_ON_PRIMARY_CONTAINER,
    CONF_ON_SECONDARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE,
    CONF_PRIMARY,
    CONF_PRIMARY_CONTAINER,
    CONF_SECONDARY_CONTAINER,
    CONF_SURFACE_CONTAINER_HIGH,
    CONF_SURFACE_CONTAINER_LOW,
    get_tokens,
    motion,
)
from .dpi import dp
from .elevation import elevation_props
from .helpers import (
    add_style,
    apply_layout,
    blend,
    clear_touch_hover,
    disable_default_theme,
    drop_none,
    focus_enabled,
    focus_ring,
    make_child,
    strip_theme,
    style,
)
from .icons import ICON_SCHEMA
from .typography import font

CONF_MD3_BUTTON = "md3_button"
CONF_MD3_ICON_BUTTON = "md3_icon_button"

FILLED = "filled"
TONAL = "tonal"
ELEVATED = "elevated"
OUTLINED = "outlined"
TEXT = "text"
FAB = "fab"
FAB_EXTENDED = "fab_extended"

VARIANTS = (FILLED, TONAL, ELEVATED, OUTLINED, TEXT, FAB, FAB_EXTENDED)

STANDARD = "standard"
ICON_VARIANTS = (STANDARD, FILLED, TONAL, OUTLINED)

# M3 common button metrics.
HEIGHT = 40
RADIUS = 20
PAD_HORIZONTAL = 24
PAD_HORIZONTAL_WITH_ICON = 16
PAD_HORIZONTAL_TEXT = 12
ICON_GAP = 8
FAB_SIZE = 56
FAB_RADIUS = 16

# Icon button: 40dp visual, 48dp touch target through the ext click area.
ICON_BUTTON_SIZE = 40
ICON_BUTTON_EXT_CLICK = 4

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
        cv.Optional(CONF_VARIANT, default=FILLED): cv.one_of(*VARIANTS, lower=True),
        cv.Optional(CONF_TEXT): cv.string,
        cv.Optional(CONF_ICON): ICON_SCHEMA,
    }
)

MD3_ICON_BUTTON_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_VARIANT, default=STANDARD): cv.one_of(
            *ICON_VARIANTS, lower=True
        ),
        cv.Required(CONF_ICON): ICON_SCHEMA,
    }
)


def _label_colour(variant: str, tokens: dict) -> int:
    """The state layer of an M3 button is always its own label colour."""

    if variant == FILLED:
        return tokens[CONF_ON_PRIMARY]
    if variant in (TONAL, FAB, FAB_EXTENDED):
        return tokens[CONF_ON_PRIMARY_CONTAINER]
    return tokens[CONF_PRIMARY]


def _container_colour(variant: str, tokens: dict):
    """The opaque container of a variant, or ``None`` when it is transparent."""

    if variant == FILLED:
        return tokens[CONF_PRIMARY]
    if variant == TONAL:
        return tokens[CONF_SECONDARY_CONTAINER]
    if variant == ELEVATED:
        return tokens[CONF_SURFACE_CONTAINER_LOW]
    if variant in (FAB, FAB_EXTENDED):
        return tokens[CONF_PRIMARY_CONTAINER]
    return None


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
        "text_font": font(tokens, "label_large"),
    }
    if variant == FILLED:
        props.update(bg_color=tokens[CONF_PRIMARY], bg_opa=1.0)
    elif variant == TONAL:
        props.update(bg_color=tokens[CONF_SECONDARY_CONTAINER], bg_opa=1.0)
    elif variant == ELEVATED:
        props.update(
            bg_color=tokens[CONF_SURFACE_CONTAINER_LOW],
            bg_opa=1.0,
            **elevation_props(tokens, 1),
        )
    elif variant in (FAB, FAB_EXTENDED):
        props.update(
            height=FAB_SIZE,
            radius=FAB_RADIUS,
            width=FAB_SIZE if variant == FAB else None,
            pad_left=16 if variant == FAB_EXTENDED else 0,
            pad_right=20 if variant == FAB_EXTENDED else 0,
            bg_color=tokens[CONF_PRIMARY_CONTAINER],
            bg_opa=1.0,
            **elevation_props(tokens, 3),
        )
    elif variant == OUTLINED:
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


def _focus_colour(variant: str, tokens: dict) -> int:
    """M3: filled/tonal/elevated/outlined use on-surface, text and FAB primary."""

    return (
        tokens[CONF_PRIMARY]
        if variant in (TEXT, FAB, FAB_EXTENDED)
        else tokens[CONF_ON_SURFACE]
    )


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
    if variant in (FILLED, TONAL, ELEVATED):
        props.update(
            bg_color=tokens[CONF_ON_SURFACE],
            bg_opa=0.12,
            shadow_width=0,
            drop_shadow_opa=0.0,
        )
    elif variant in (FAB, FAB_EXTENDED):
        props.update(
            bg_color=tokens[CONF_SURFACE_CONTAINER_HIGH],
            bg_opa=1.0,
            drop_shadow_opa=0.0,
        )
    elif variant == OUTLINED:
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
        return ("button", "label")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        variant = config[CONF_VARIANT]
        has_icon = CONF_ICON in config
        motion.ensure_motion()
        add_lv_use("button", "label", TYPE_FLEX)

        strip_theme(var)
        disable_default_theme(var)

        base = style(
            f"md3_button_{variant}{'_icon' if has_icon else ''}",
            _variant_props(variant, tokens, has_icon),
        )
        base_style = await base.get_var()
        add_style(var, base_style)
        cg.add(motion.add_state_transition(base_style))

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
            state_var = await state_style.get_var()
            cg.add(motion.add_state_transition(state_var))
            add_style(var, state_var, selector)
        clear_touch_hover(var)

        if focus_enabled(tokens):
            ring = focus_ring(_focus_colour(variant, tokens))
            for state in ("FOCUSED", "FOCUS_KEY"):
                add_style(
                    var,
                    await style(f"md3_button_{variant}_focus", ring).get_var(),
                    f"LV_STATE_{state}",
                )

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


def _icon_colour(variant: str, tokens: dict) -> int:
    if variant == FILLED:
        return tokens[CONF_ON_PRIMARY]
    if variant == TONAL:
        return tokens[CONF_ON_SECONDARY_CONTAINER]
    return tokens[CONF_ON_SURFACE_VARIANT]


def _icon_container(variant: str, tokens: dict):
    if variant == FILLED:
        return tokens[CONF_PRIMARY]
    if variant == TONAL:
        return tokens[CONF_SECONDARY_CONTAINER]
    return None


def _icon_props(variant: str, tokens: dict) -> dict:
    props = {
        "width": ICON_BUTTON_SIZE,
        "height": ICON_BUTTON_SIZE,
        "radius": ICON_BUTTON_SIZE // 2,
        "pad_all": 0,
        "border_width": 0,
        "shadow_width": 0,
        "text_color": _icon_colour(variant, tokens),
    }
    if variant == FILLED:
        props.update(bg_color=tokens[CONF_PRIMARY], bg_opa=1.0)
    elif variant == TONAL:
        props.update(bg_color=tokens[CONF_SECONDARY_CONTAINER], bg_opa=1.0)
    elif variant == OUTLINED:
        props.update(
            bg_opa=0.0,
            border_width=1,
            border_color=tokens[CONF_OUTLINE],
            border_opa=1.0,
        )
    else:
        props.update(bg_opa=0.0)
    return drop_none(props)


def _icon_state_props(variant: str, tokens: dict, state: str) -> dict:
    colour = _icon_colour(variant, tokens)
    if state in ("hovered", "pressed"):
        alpha = 0.08 if state == "hovered" else 0.10
        if (base := _icon_container(variant, tokens)) is not None:
            return {"bg_color": blend(base, colour, alpha), "bg_opa": 1.0}
        return {"bg_color": colour, "bg_opa": alpha}
    # disabled: on-surface 38 % foreground, 12 % container when there is one
    props = {"text_color": tokens[CONF_ON_SURFACE], "text_opa": 0.38}
    if variant in (FILLED, TONAL):
        props.update(bg_color=tokens[CONF_ON_SURFACE], bg_opa=0.12)
    elif variant == OUTLINED:
        props.update(border_color=tokens[CONF_ON_SURFACE], border_opa=0.12)
    return props


class Md3IconButtonType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_ICON_BUTTON,
            lv_button_t,
            (CONF_MAIN,),
            MD3_ICON_BUTTON_SCHEMA,
            lv_name="button",
            # icon and variant are baked into styles; only common properties
            # (visibility, position, state) change at run time
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("button", "label")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        variant = config[CONF_VARIANT]
        motion.ensure_motion()
        add_lv_use("button", "label", TYPE_FLEX)

        strip_theme(var)
        disable_default_theme(var)
        icon_base = await style(
            f"md3_icon_button_{variant}", _icon_props(variant, tokens)
        ).get_var()
        add_style(var, icon_base)
        cg.add(motion.add_state_transition(icon_base))

        for state, selector in (
            ("hovered", "LV_STATE_HOVERED"),
            ("pressed", "LV_STATE_PRESSED"),
            ("disabled", "LV_STATE_DISABLED"),
        ):
            icon_state = await style(
                f"md3_icon_button_{variant}_{state}",
                _icon_state_props(variant, tokens, state),
            ).get_var()
            cg.add(motion.add_state_transition(icon_state))
            add_style(var, icon_state, selector)
        clear_touch_hover(var)

        if focus_enabled(tokens):
            ring = focus_ring(_icon_colour(variant, tokens))
            for state in ("FOCUSED", "FOCUS_KEY"):
                add_style(
                    var,
                    await style(f"md3_icon_button_{variant}_focus", ring).get_var(),
                    f"LV_STATE_{state}",
                )

        # 40dp visual, 48dp touch target; M3 gives every icon button a 4dp
        # margin, so the bar can lay them out edge to edge.
        lv.obj_set_ext_click_area(var, dp(ICON_BUTTON_EXT_CLICK))
        apply_layout(var, dict(BUTTON_LAYOUT))
        await make_child(
            var,
            f"{config[CONF_ID].id}_icon",
            label_spec,
            drop_none(
                {
                    CONF_TEXT: config[CONF_ICON],
                    "text_font": tokens.get(CONF_FONT_ICON),
                }
            ),
        )


md3_button_spec = Md3ButtonType()
md3_icon_button_spec = Md3IconButtonType()
