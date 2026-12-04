r"""`md3_entity_card` — the shared card for entity tiles.

One widget covers the cards a home dashboard repeats dozens of times: a
leading icon in a tinted circle, a title with a supporting line, an optional
trailing value or control, and a body for whatever the entity needs (a slider,
a switch, a row of buttons).

    - md3_entity_card:
        id: card_floor_lamp
        icon: "mdi:floor-lamp"
        title: "Floor lamp"
        supporting: "70 %"
        trailing:                       # right aligned in the header
          - md3_switch: {id: sw_floor}
        widgets:                        # body, full card width
          - md3_slider: {id: brightness, size: l, shape: tile}

The card is the layout container itself: the header is built once, the
`widgets:` entries are added as its children in a 12dp column, so a card with
one slider is just a header plus a slider. A card without `on_click:` is a
passive surface; with one it gets the M3 hover/press state layers.

Metrics follow the Home Assistant card: 20dp corner radius, 16dp padding,
44dp icon circle, title-medium title, body-medium supporting, 12dp gap. The
surface is the card colour (surface-container-low), with a 1dp outline-variant
border in the outlined variant, so a dashboard of cards reads as one grid.

`on_click:` makes the *whole card* the touch target, which is what a small
panel needs: the body widget (a brightness slider) keeps its own drag, and a
tap anywhere else - the header, the icon, the padding - toggles the entity:

    - md3_entity_card:
        id: card_floor_lamp
        on_click:
          - lvgl.md3_entity_card.update:
              id: card_floor_lamp
              supporting: "Off"
              icon_color: on_surface_variant
              icon_container: surface_container_high

`lvgl.md3_entity_card.update` rewrites the header built at creation: `title`,
`supporting` (a string or a lambda), `icon`, `icon_color` and
`icon_container`. It only touches the keys it carries, so a toggle can change
the supporting line and the icon tint and leave the rest alone. The labels only
exist if the card was created with them.
"""

import json

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ICON, CONF_ID, CONF_VALUE, CONF_VARIANT
from esphome.core import TimePeriodMilliseconds
from esphome.cpp_generator import MockObj

from ..const import CONF_SUPPORTING
from ..lvgl import lv_validation as lvalid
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
    literal,
)
from ..lvgl.lvcode import lv
from ..lvgl.schemas import any_widget_schema
from ..lvgl.widgets import WidgetType, widget_to_code
from ..lvgl.widgets.label import label_spec
from ..lvgl.widgets.obj import obj_spec
from . import (
    CONF_FONT_ICON,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE_VARIANT,
    CONF_SURFACE_CONTAINER_HIGH,
    CONF_SURFACE_CONTAINER_LOW,
    get_tokens,
    motion,
)
from .colors import COLOR_SCHEMA, resolve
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
    grow,
    make_child,
    strip_theme,
    style,
)
from .icons import ICON_SCHEMA
from .typography import font

CONF_MD3_ENTITY_CARD = "md3_entity_card"
CONF_ICON_COLOR = "icon_color"
CONF_ICON_CONTAINER = "icon_container"
CONF_TRAILING = "trailing"

FILLED = "filled"
ELEVATED = "elevated"
OUTLINED = "outlined"
VARIANTS = (FILLED, ELEVATED, OUTLINED)

RADIUS = 20
PAD = 16
GAP = 12
ICON_SIZE = 44
ICON_GAP = 12
TEXT_GAP = 2
TRAILING_GAP = 8

DEFAULT_ELEVATION = {FILLED: 0, ELEVATED: 1, OUTLINED: 0}

HEADER_ROW = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
    CONF_PAD_ROW: 0,
}
TEXT_COLUMN = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_START",
    CONF_PAD_ROW: TEXT_GAP,
}
CARD_LAYOUT = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_START",
    CONF_PAD_ROW: GAP,
}
TRAILING_ROW = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_END",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
}

MD3_ENTITY_CARD_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_VARIANT, default=OUTLINED): cv.one_of(*VARIANTS, lower=True),
        cv.Optional(CONF_ELEVATION): elevation,
        cv.Optional(CONF_ICON): ICON_SCHEMA,
        cv.Optional(CONF_ICON_COLOR, default="on_primary_container"): COLOR_SCHEMA,
        cv.Optional(CONF_ICON_CONTAINER, default="primary_container"): COLOR_SCHEMA,
        cv.Optional(CONF_TITLE): cv.string,
        cv.Optional(CONF_SUPPORTING): cv.string,
        cv.Optional(CONF_VALUE): cv.string,
        cv.Optional(CONF_TRAILING): any_widget_schema(),
    }
)


def _card_props(variant: str, tokens: dict, level: int) -> dict:
    props = {
        "width": "lv_pct(100)",
        # a plain lv_obj defaults to 130x130, so a card asks for content sizing
        "height": "LV_SIZE_CONTENT",
        "radius": RADIUS,
        "border_width": 0,
        "shadow_width": 0,
        "pad_all": PAD,
        # the header and every body widget are separated by the same gap
        CONF_PAD_ROW: GAP,
        "text_color": tokens[CONF_ON_SURFACE],
        "bg_color": tokens[CONF_SURFACE_CONTAINER_LOW],
        "bg_opa": 1.0,
        **elevation_props(tokens, level),
    }
    if variant == FILLED:
        props["bg_color"] = tokens[CONF_SURFACE_CONTAINER_HIGH]
    if variant == OUTLINED:
        props.update(
            border_width=1,
            border_color=tokens[CONF_OUTLINE_VARIANT],
            border_opa=1.0,
        )
    return drop_none(props)


class Md3EntityCardType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_ENTITY_CARD,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_ENTITY_CARD_SCHEMA,
            lv_name="obj",
            # the header is built once; an update rewrites the parts it names
            # (see to_code) and the shared properties on top of that
            modify_schema={
                cv.Optional(CONF_TITLE): cv.string,
                cv.Optional(CONF_SUPPORTING): cv.templatable(cv.string),
                cv.Optional(CONF_ICON): ICON_SCHEMA,
                cv.Optional(CONF_ICON_COLOR): COLOR_SCHEMA,
                cv.Optional(CONF_ICON_CONTAINER): COLOR_SCHEMA,
            },
        )

    def get_uses(self) -> tuple:
        return ("obj", "label")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        widget_id = config[CONF_ID].id
        variant = config[CONF_VARIANT]
        supporting = config.get(CONF_SUPPORTING)
        level = config.get(CONF_ELEVATION, DEFAULT_ELEVATION[variant])
        container = tokens[CONF_SURFACE_CONTAINER_LOW]
        add_lv_use("label", TYPE_FLEX)

        strip_theme(var)
        disable_default_theme(var)
        card_style = await style(
            f"md3_entity_card_{variant}_{level}",
            _card_props(variant, tokens, level),
        ).get_var()
        add_style(var, card_style)
        cg.add(motion.add_state_transition(card_style))
        apply_layout(var, dict(CARD_LAYOUT))
        config.setdefault("clickable", False)
        config.setdefault("scrollable", False)

        for state, alpha in (("hovered", 0.08), ("pressed", 0.10)):
            layer = await style(
                f"md3_entity_card_{variant}_{state}",
                {
                    "bg_color": blend(container, tokens[CONF_ON_SURFACE], alpha),
                    "bg_opa": 1.0,
                },
            ).get_var()
            cg.add(motion.add_state_transition(layer))
            add_style(var, layer, f"LV_STATE_{state.upper()}")
        clear_touch_hover(var)

        if focus_enabled(tokens):
            ring = focus_ring(tokens[CONF_ON_SURFACE])
            for state in ("FOCUSED", "FOCUS_KEY"):
                add_style(
                    var,
                    await style("md3_entity_card_focus", ring).get_var(),
                    f"LV_STATE_{state}",
                )

        header = await make_child(
            var,
            f"{widget_id}_header",
            obj_spec,
            {
                "width": "lv_pct(100)",
                "height": "LV_SIZE_CONTENT",
                "radius": 0,
                "border_width": 0,
                "shadow_width": 0,
                "bg_opa": 0.0,
                "pad_all": 0,
                "pad_column": ICON_GAP,
                "clickable": False,
                "scrollable": False,
            },
        )
        apply_layout(header, dict(HEADER_ROW))

        if icon := config.get(CONF_ICON):
            circle_colour = resolve(tokens, config[CONF_ICON_CONTAINER])
            icon_colour = resolve(tokens, config[CONF_ICON_COLOR])
            circle = await make_child(
                header,
                f"{widget_id}_icon_circle",
                obj_spec,
                {
                    "width": ICON_SIZE,
                    "height": ICON_SIZE,
                    "radius": ICON_SIZE // 2,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_all": 0,
                    "bg_color": circle_colour,
                    "bg_opa": 1.0,
                    # an update action changes these colours at run time (a
                    # light that turns off greys its icon); the transition is
                    # what makes it read as a state change, not a redraw
                    "anim_duration": TimePeriodMilliseconds(
                        milliseconds=motion.STATE_DURATION
                    ),
                    "clickable": False,
                    "scrollable": False,
                },
            )
            await make_child(
                circle,
                f"{widget_id}_icon",
                label_spec,
                drop_none(
                    {
                        "text": icon,
                        "align": "CENTER",
                        "text_font": tokens.get(CONF_FONT_ICON),
                        "text_color": icon_colour,
                        "anim_duration": TimePeriodMilliseconds(
                            milliseconds=motion.STATE_DURATION
                        ),
                    }
                ),
            )

        text_column = await make_child(
            header,
            f"{widget_id}_text",
            obj_spec,
            {
                "height": "LV_SIZE_CONTENT",
                "radius": 0,
                "border_width": 0,
                "shadow_width": 0,
                "bg_opa": 0.0,
                "pad_all": 0,
                "clickable": False,
                "scrollable": False,
            },
        )
        grow(text_column, 1)
        apply_layout(text_column, dict(TEXT_COLUMN))
        if title := config.get(CONF_TITLE):
            await make_child(
                text_column,
                f"{widget_id}_title",
                label_spec,
                drop_none(
                    {
                        "text": title,
                        "text_font": font(tokens, "title_medium"),
                        "text_color": tokens[CONF_ON_SURFACE],
                    }
                ),
            )
        if supporting is not None:
            await make_child(
                text_column,
                f"{widget_id}_supporting",
                label_spec,
                drop_none(
                    {
                        "text": supporting,
                        "text_font": font(tokens, "body_medium"),
                        "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                    }
                ),
            )

        trailing = config.get(CONF_TRAILING)
        value = config.get(CONF_VALUE)
        if trailing or value:
            trailing_row = await make_child(
                header,
                f"{widget_id}_trailing",
                obj_spec,
                {
                    "width": "LV_SIZE_CONTENT",
                    "height": "LV_SIZE_CONTENT",
                    "radius": 0,
                    "border_width": 0,
                    "shadow_width": 0,
                    "bg_opa": 0.0,
                    "pad_all": 0,
                    "pad_column": TRAILING_GAP,
                    "clickable": False,
                    "scrollable": False,
                },
            )
            apply_layout(trailing_row, dict(TRAILING_ROW))
            if value:
                await make_child(
                    trailing_row,
                    f"{widget_id}_value",
                    label_spec,
                    drop_none(
                        {
                            "text": value,
                            "width": "LV_SIZE_CONTENT",
                            "text_font": font(tokens, "title_small"),
                            "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                        }
                    ),
                )
            for entry in trailing or ():
                w_type, w_config = next(iter(entry.items()))
                await widget_to_code(w_config, w_type, trailing_row)

    async def to_code(self, w, config: dict) -> None:
        """Rewrite the parts an update action names, leaving the rest alone.

        Creation sets everything through the child properties; only an update
        action carries its targets as a *list* of ids, which is what separates
        the two paths here. The children are found by the names this module
        builds them with (`<card>_title`, `<card>_supporting`, `<card>_icon`,
        `<card>_icon_circle`); a key whose child was never created - a card
        without an icon, or without a supporting line - would not compile, so
        an update only names the parts its card actually has.
        """

        targets = config.get(CONF_ID)
        if not isinstance(targets, list):
            return
        tokens = get_tokens()
        title = config.get(CONF_TITLE)
        supporting = config.get(CONF_SUPPORTING)
        icon = config.get(CONF_ICON)
        icon_colour = config.get(CONF_ICON_COLOR)
        circle_colour = config.get(CONF_ICON_CONTAINER)
        for entry in targets:
            if isinstance(entry, dict):
                entry = entry.get(CONF_ID, entry)
            name = getattr(entry, "id", entry)
            if title is not None:
                lv.call("label_set_text", MockObj(f"{name}_title"), json.dumps(title))
            if supporting is not None:
                lv.call(
                    "label_set_text",
                    MockObj(f"{name}_supporting"),
                    await lvalid.lv_text.process(supporting, args=[]),
                )
            if icon is not None:
                lv.call("label_set_text", MockObj(f"{name}_icon"), json.dumps(icon))
            if icon_colour is not None:
                self._set_colour(
                    f"{name}_icon", "obj_set_style_text_color", tokens, icon_colour
                )
            if circle_colour is not None:
                self._set_colour(
                    f"{name}_icon_circle",
                    "obj_set_style_bg_color",
                    tokens,
                    circle_colour,
                )

    @staticmethod
    def _set_colour(target: str, call: str, tokens: dict, colour_role: str) -> None:
        """Paint one child with a role colour, the way creation does."""

        colour = resolve(tokens, colour_role)
        lv.call(
            call,
            MockObj(target),
            literal(f"lv_color_hex(0x{colour:06X})"),
            literal("LV_PART_MAIN"),
        )


md3_entity_card_spec = Md3EntityCardType()
