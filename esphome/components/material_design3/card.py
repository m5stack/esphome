"""`md3_card` — a Material 3 card.

    - md3_card:
        variant: elevated          # filled | elevated | outlined
        elevation: 2               # optional, overrides the variant default
        title: "Living room"
        supporting: "3 devices"
        on_click: [...]            # makes the card interactive
        widgets:
          - label: {...}

The card is the container itself: children under `widgets:` are laid out in a
16dp padded column and inherit the card's text colour, so a card with only
labels needs no styling of its own.

M3 metrics: 12dp corner radius, 16dp padding, filled = surface-container-highest,
elevated = surface-container-low + elevation 1, outlined = surface + 1dp
outline-variant. A clickable card gets the standard on-surface state layers
(hover 8 %, press 10 %).
"""

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_VARIANT

from ..const import CONF_SUPPORTING
from ..lvgl.defines import (
    CONF_FLEX_ALIGN_CROSS,
    CONF_FLEX_ALIGN_MAIN,
    CONF_FLEX_ALIGN_TRACK,
    CONF_FLEX_FLOW,
    CONF_MAIN,
    CONF_PAD_ROW,
    CONF_TITLE,
    TYPE_FLEX,
    add_lv_use,
)
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.label import label_spec
from ..lvgl.widgets.obj import obj_spec
from . import (
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE_VARIANT,
    CONF_SURFACE,
    CONF_SURFACE_CONTAINER_HIGHEST,
    CONF_SURFACE_CONTAINER_LOW,
    get_tokens,
    motion,
)
from .colors import COLOR_SCHEMA, resolve, style_name
from .elevation import CONF_ELEVATION, elevation, elevation_props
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
from .typography import font

CONF_MD3_CARD = "md3_card"
CONF_CONTAINER = "container"
CONF_CONTENT = "content"

FILLED = "filled"
ELEVATED = "elevated"
OUTLINED = "outlined"
VARIANTS = (FILLED, ELEVATED, OUTLINED)

RADIUS = 12
PAD = 16
TITLE_GAP = 4

DEFAULT_ELEVATION = {FILLED: 0, ELEVATED: 1, OUTLINED: 0}

CARD_LAYOUT = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_START",
    CONF_PAD_ROW: TITLE_GAP,
}

MD3_CARD_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_VARIANT, default=FILLED): cv.one_of(*VARIANTS, lower=True),
        cv.Optional(CONF_ELEVATION): elevation,
        cv.Optional(CONF_TITLE): cv.string,
        cv.Optional(CONF_SUPPORTING): cv.string,
        # A tinted card is still a card: the container and its content colour
        # are roles, so a "light is on" tile can be secondary-container without
        # leaving the design system.
        cv.Optional(CONF_CONTAINER): COLOR_SCHEMA,
        cv.Optional(CONF_CONTENT): COLOR_SCHEMA,
    }
)


def _container_colour(variant: str, tokens: dict) -> int:
    if variant == FILLED:
        return tokens[CONF_SURFACE_CONTAINER_HIGHEST]
    if variant == ELEVATED:
        return tokens[CONF_SURFACE_CONTAINER_LOW]
    return tokens[CONF_SURFACE]


def _card_props(
    variant: str,
    tokens: dict,
    elevation_level: int,
    container: int,
    content: int,
) -> dict:
    props = {
        "width": "lv_pct(100)",
        # a plain lv_obj defaults to 130x130 (LV_DPI_DEF), so a card has to ask
        # for content sizing explicitly
        "height": "LV_SIZE_CONTENT",
        "radius": RADIUS,
        "border_width": 0,
        "shadow_width": 0,
        "pad_all": PAD,
        "text_color": content,
        "bg_color": container,
        "bg_opa": 1.0,
        **elevation_props(tokens, elevation_level),
    }
    if variant == OUTLINED:
        props.update(
            border_width=1,
            border_color=tokens[CONF_OUTLINE_VARIANT],
            border_opa=1.0,
        )
    return drop_none(props)


class Md3CardType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_CARD,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_CARD_SCHEMA,
            lv_name="obj",
            # the card's header is built once; only common properties change
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("obj", "label")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        variant = config[CONF_VARIANT]
        widget_id = config[CONF_ID].id
        motion.ensure_motion()
        level = config.get(CONF_ELEVATION, DEFAULT_ELEVATION[variant])
        container_override = config.get(CONF_CONTAINER)
        content_override = config.get(CONF_CONTENT)
        container = (
            resolve(tokens, container_override)
            if container_override is not None
            else _container_colour(variant, tokens)
        )
        content = (
            resolve(tokens, content_override)
            if content_override is not None
            else tokens[CONF_ON_SURFACE]
        )
        # Styles are cached by name, so a tinted card needs its own name.
        colour_suffix = ""
        if container_override is not None or content_override is not None:
            colour_suffix = (
                f"_{style_name(container_override if container_override is not None else container)}"
                f"_{style_name(content_override if content_override is not None else content)}"
            )
        supporting_colour = (
            blend(content, container, 0.18)
            if content_override is not None
            else tokens[CONF_ON_SURFACE_VARIANT]
        )
        add_lv_use("label", TYPE_FLEX)

        strip_theme(var)
        disable_default_theme(var)
        card_style = await style(
            f"md3_card_{variant}_{level}{colour_suffix}",
            _card_props(variant, tokens, level, container, content),
        ).get_var()
        add_style(var, card_style)
        cg.add(motion.add_state_transition(card_style))
        apply_layout(var, dict(CARD_LAYOUT))

        # A card is a passive surface unless it carries an action. The trigger
        # pass flips `clickable` on when `on_click:` is present, so the state
        # layers below only ever show on an interactive card.
        config.setdefault("clickable", False)
        config.setdefault("scrollable", False)

        for state, alpha in (("hovered", 0.08), ("pressed", 0.10)):
            layer = await style(
                f"md3_card_{variant}_{state}{colour_suffix}",
                {
                    "bg_color": blend(container, content, alpha),
                    "bg_opa": 1.0,
                },
            ).get_var()
            cg.add(motion.add_state_transition(layer))
            add_style(var, layer, f"LV_STATE_{state.upper()}")
        clear_touch_hover(var)

        if focus_enabled(tokens):
            ring = focus_ring(content)
            for state in ("FOCUSED", "FOCUS_KEY"):
                add_style(
                    var,
                    await style("md3_card_focus", ring).get_var(),
                    f"LV_STATE_{state}",
                )

        if title := config.get(CONF_TITLE):
            await make_child(
                var,
                f"{widget_id}_title",
                label_spec,
                drop_none(
                    {
                        "text": title,
                        "text_color": content,
                        "text_font": font(tokens, "title_medium"),
                    }
                ),
            )
        if supporting := config.get(CONF_SUPPORTING):
            await make_child(
                var,
                f"{widget_id}_supporting",
                label_spec,
                drop_none(
                    {
                        "text": supporting,
                        "text_color": supporting_colour,
                        "text_font": font(tokens, "body_medium"),
                    }
                ),
            )


md3_card_spec = Md3CardType()
