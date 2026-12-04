"""Material 3 containment: lists, list items and dividers.

A list is data, not a tree of YAML containers, so Python builds it:

    - md3_list:
        id: radios
        variant: outlined          # plain | filled | outlined
        dividers: true
        items:
          - headline: "Wi-Fi"
            supporting: "Connected to Home"
            leading_icon: "mdi:wifi"
            active: true
            on_click: [...]
          - headline: "Bluetooth"
            leading_icon: "mdi:bluetooth"
            widgets:               # any widget lands in the trailing slot
              - md3_switch: {id: sw_bt}

Every item is an `md3_list_item` (a 56dp one-line or 72dp two-line row) and
`md3_list` inserts the dividers, so the common case needs no manual layout.

M3 metrics: 56dp one line / 72dp two lines, 16dp side insets, 24dp leading
icon, 16dp between icon and text, headline body-large, supporting body-medium.
The selected (active) row is secondary-container with on-secondary-container
content; hover and press use the standard 8 %/10 % state layers.
"""

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ACTIVE, CONF_ID, CONF_ITEMS, CONF_TEXT, CONF_VARIANT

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
    literal,
)
from ..lvgl.lvcode import lv
from ..lvgl.schemas import container_schema
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.label import label_spec
from ..lvgl.widgets.obj import obj_spec
from . import (
    CONF_FONT_ICON,
    CONF_ON_SECONDARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE_VARIANT,
    CONF_SECONDARY_CONTAINER,
    CONF_SURFACE,
    CONF_SURFACE_CONTAINER,
    get_tokens,
    motion,
)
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
    make_widget,
    strip_theme,
    style,
)
from .icons import ICON_SCHEMA
from .typography import font

CONF_MD3_LIST = "md3_list"
CONF_MD3_LIST_ITEM = "md3_list_item"
CONF_MD3_DIVIDER = "md3_divider"
CONF_HEADLINE = "headline"
CONF_LEADING_ICON = "leading_icon"
CONF_TRAILING_ICON = "trailing_icon"
CONF_TRAILING_TEXT = "trailing_text"
CONF_DIVIDERS = "dividers"
CONF_INSET = "inset"

PLAIN = "plain"
FILLED = "filled"
OUTLINED = "outlined"
LIST_VARIANTS = (PLAIN, FILLED, OUTLINED)

ONE_LINE = 56
TWO_LINE = 72
SIDE_PAD = 16
ICON_GAP = 16
TEXT_GAP = 2
DIVIDER = 1
DIVIDER_INSET = 16

COLUMN_START = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_START",
    CONF_PAD_ROW: 0,
}
ROW_CENTER = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
    CONF_PAD_ROW: 0,
}
HEADER_COLUMN = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_START",
    CONF_PAD_ROW: 2,
}
TEXT_COLUMN = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_START",
    CONF_PAD_ROW: TEXT_GAP,
}

MD3_DIVIDER_SCHEMA = cv.Schema({cv.Optional(CONF_INSET, default=False): cv.boolean})

MD3_LIST_ITEM_SCHEMA = cv.Schema(
    {
        cv.Required(CONF_HEADLINE): cv.string,
        cv.Optional(CONF_SUPPORTING): cv.string,
        cv.Optional(CONF_LEADING_ICON): ICON_SCHEMA,
        cv.Optional(CONF_TRAILING_ICON): ICON_SCHEMA,
        cv.Optional(CONF_TRAILING_TEXT): cv.string,
        cv.Optional(CONF_ACTIVE, default=False): cv.boolean,
    }
)


class Md3DividerType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_DIVIDER,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_DIVIDER_SCHEMA,
            lv_name="obj",
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("obj",)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        strip_theme(var)
        disable_default_theme(var)
        add_style(
            var,
            await style(
                "md3_divider",
                {
                    "width": "lv_pct(100)",
                    "height": DIVIDER,
                    "radius": 0,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_top": 0,
                    "pad_bottom": 0,
                    "pad_right": 0,
                    "pad_left": DIVIDER_INSET if config[CONF_INSET] else 0,
                    "bg_opa": 0.0,
                },
            ).get_var(),
        )
        # A divider must not swallow presses aimed at the row underneath it.
        config["clickable"] = False
        config["scrollable"] = False
        await make_child(
            var,
            f"{config[CONF_ID].id}_line",
            obj_spec,
            {
                "width": "lv_pct(100)",
                "height": DIVIDER,
                "radius": 0,
                "border_width": 0,
                "shadow_width": 0,
                "pad_all": 0,
                "bg_color": tokens[CONF_OUTLINE_VARIANT],
                "bg_opa": 1.0,
                "clickable": False,
                "scrollable": False,
            },
        )


md3_divider_spec = Md3DividerType()


class Md3ListItemType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_LIST_ITEM,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_LIST_ITEM_SCHEMA,
            lv_name="obj",
            # the row is built once; only common properties change at run time
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("obj", "label")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        widget_id = config[CONF_ID].id
        motion.ensure_motion()
        active = config[CONF_ACTIVE]
        supporting = config.get(CONF_SUPPORTING)
        add_lv_use("label", TYPE_FLEX)

        strip_theme(var)
        disable_default_theme(var)
        # Rows are passive until they carry an action; the trigger pass turns
        # clickability on for `on_click:`.
        config.setdefault("clickable", False)
        config.setdefault("scrollable", False)
        item_style = await style(
            "md3_list_item_checked" if active else "md3_list_item",
            self._item_props(tokens, active, supporting is not None),
        ).get_var()
        add_style(var, item_style)
        cg.add(motion.add_state_transition(item_style))
        apply_layout(var, dict(ROW_CENTER))

        # M3 state layers. An inactive row is transparent, so a translucent
        # layer can composite against the list surface directly; the selected
        # row has an opaque container and needs the layer pre-blended.
        for state, alpha in (("hovered", 0.08), ("pressed", 0.10)):
            layer = {
                "bg_color": tokens[CONF_ON_SURFACE],
                "bg_opa": alpha,
            }
            checked_layer = {
                "bg_color": blend(
                    tokens[CONF_SECONDARY_CONTAINER], tokens[CONF_ON_SURFACE], alpha
                ),
                "bg_opa": 1.0,
            }
            for name, props, checked in (
                ("", layer, False),
                ("_checked", checked_layer, True),
            ):
                layer = await style(f"md3_list_item_{state}{name}", props).get_var()
                cg.add(motion.add_state_transition(layer))
                add_style(
                    var,
                    layer,
                    f"LV_STATE_{state.upper()}"
                    + (" | LV_STATE_CHECKED" if checked else ""),
                )
        clear_touch_hover(var)

        if focus_enabled(tokens):
            ring = focus_ring(tokens[CONF_ON_SURFACE])
            for state in ("FOCUSED", "FOCUS_KEY"):
                add_style(
                    var,
                    await style("md3_list_item_focus", ring).get_var(),
                    f"LV_STATE_{state}",
                )

        if active:
            lv.obj_add_state(var, literal("LV_STATE_CHECKED"))

        headline_colour = (
            tokens[CONF_ON_SECONDARY_CONTAINER] if active else tokens[CONF_ON_SURFACE]
        )
        detail_colour = (
            tokens[CONF_ON_SECONDARY_CONTAINER]
            if active
            else tokens[CONF_ON_SURFACE_VARIANT]
        )

        if icon := config.get(CONF_LEADING_ICON):
            await make_child(
                var,
                f"{widget_id}_leading",
                label_spec,
                drop_none(
                    {
                        CONF_TEXT: icon,
                        "text_font": tokens.get(CONF_FONT_ICON),
                        "text_color": detail_colour,
                    }
                ),
            )

        text_column = await make_child(
            var,
            f"{widget_id}_text",
            obj_spec,
            {
                "height": "LV_SIZE_CONTENT",
                "radius": 0,
                "border_width": 0,
                "bg_opa": 0.0,
                "pad_all": 0,
                "clickable": False,
                "scrollable": False,
            },
        )
        grow(text_column, 1)
        apply_layout(text_column, dict(TEXT_COLUMN))
        await make_child(
            text_column,
            f"{widget_id}_headline",
            label_spec,
            drop_none(
                {
                    CONF_TEXT: config[CONF_HEADLINE],
                    "text_font": font(tokens, "body_large"),
                    "text_color": headline_colour,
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
                        CONF_TEXT: supporting,
                        "text_font": font(tokens, "body_medium"),
                        "text_color": detail_colour,
                    }
                ),
            )

        if trailing := config.get(CONF_TRAILING_TEXT):
            await make_child(
                var,
                f"{widget_id}_trailing_text",
                label_spec,
                drop_none(
                    {
                        CONF_TEXT: trailing,
                        "text_font": font(tokens, "body_medium"),
                        "text_color": detail_colour,
                    }
                ),
            )
        if icon := config.get(CONF_TRAILING_ICON):
            await make_child(
                var,
                f"{widget_id}_trailing_icon",
                label_spec,
                drop_none(
                    {
                        CONF_TEXT: icon,
                        "text_font": tokens.get(CONF_FONT_ICON),
                        "text_color": detail_colour,
                    }
                ),
            )

    @staticmethod
    def _item_props(tokens: dict, active: bool, two_line: bool) -> dict:
        props = {
            "width": "lv_pct(100)",
            "height": TWO_LINE if two_line else ONE_LINE,
            "radius": 0,
            "border_width": 0,
            "shadow_width": 0,
            "pad_top": 0,
            "pad_bottom": 0,
            "pad_left": SIDE_PAD,
            "pad_right": SIDE_PAD,
            "pad_column": ICON_GAP,
            "text_color": tokens[CONF_ON_SURFACE],
        }
        if active:
            props.update(
                bg_color=tokens[CONF_SECONDARY_CONTAINER],
                bg_opa=1.0,
                text_color=tokens[CONF_ON_SECONDARY_CONTAINER],
            )
        else:
            props.update(bg_opa=0.0)
        return drop_none(props)


md3_list_item_spec = Md3ListItemType()

MD3_LIST_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_VARIANT, default=PLAIN): cv.one_of(*LIST_VARIANTS, lower=True),
        cv.Optional(CONF_TITLE): cv.string,
        cv.Optional(CONF_SUPPORTING): cv.string,
        cv.Optional(CONF_DIVIDERS, default=False): cv.boolean,
        cv.Optional(CONF_ITEMS): cv.ensure_list(container_schema(md3_list_item_spec)),
    }
)


class Md3ListType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_LIST,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_LIST_SCHEMA,
            lv_name="obj",
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("obj", "label")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        variant = config[CONF_VARIANT]
        widget_id = config[CONF_ID].id
        add_lv_use("label", TYPE_FLEX)

        strip_theme(var)
        disable_default_theme(var)
        config.setdefault("clickable", False)
        config.setdefault("scrollable", False)
        add_style(
            var,
            await style(
                f"md3_list_{variant}", self._list_props(tokens, variant)
            ).get_var(),
        )
        apply_layout(var, dict(COLUMN_START))

        if title := config.get(CONF_TITLE):
            header = await make_child(
                var,
                f"{widget_id}_header",
                obj_spec,
                {
                    "width": "lv_pct(100)",
                    "height": "LV_SIZE_CONTENT",
                    "radius": 0,
                    "border_width": 0,
                    "bg_opa": 0.0,
                    "pad_left": SIDE_PAD,
                    "pad_right": SIDE_PAD,
                    "pad_top": 8,
                    "pad_bottom": 4,
                    "clickable": False,
                    "scrollable": False,
                },
            )
            apply_layout(header, dict(HEADER_COLUMN))
            await make_child(
                header,
                f"{widget_id}_title",
                label_spec,
                drop_none(
                    {
                        CONF_TEXT: title,
                        "text_font": font(tokens, "title_medium"),
                        "text_color": tokens[CONF_ON_SURFACE],
                    }
                ),
            )
            if supporting := config.get(CONF_SUPPORTING):
                await make_child(
                    header,
                    f"{widget_id}_supporting",
                    label_spec,
                    drop_none(
                        {
                            CONF_TEXT: supporting,
                            "text_font": font(tokens, "body_medium"),
                            "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                        }
                    ),
                )

        for index, item in enumerate(config.get(CONF_ITEMS, ())):
            if index and config[CONF_DIVIDERS]:
                await make_child(
                    var,
                    f"{widget_id}_divider_{index}",
                    md3_divider_spec,
                    {"inset": True},
                )
            await make_widget(
                var,
                f"{widget_id}_item_{index}",
                md3_list_item_spec,
                item,
                wid=item.get("id"),
            )

    @staticmethod
    def _list_props(tokens: dict, variant: str) -> dict:
        props = {
            "width": "lv_pct(100)",
            "height": "LV_SIZE_CONTENT",
            "radius": 0,
            "border_width": 0,
            "shadow_width": 0,
            "pad_left": 0,
            "pad_right": 0,
            "pad_top": 0,
            "pad_bottom": 0,
        }
        if variant == FILLED:
            props.update(
                bg_color=tokens[CONF_SURFACE_CONTAINER],
                bg_opa=1.0,
                radius=12,
                pad_top=8,
                pad_bottom=8,
            )
        elif variant == OUTLINED:
            props.update(
                bg_color=tokens[CONF_SURFACE],
                bg_opa=1.0,
                radius=12,
                border_width=1,
                border_color=tokens[CONF_OUTLINE_VARIANT],
                border_opa=1.0,
                pad_top=8,
                pad_bottom=8,
            )
        else:
            props.update(bg_opa=0.0)
        return drop_none(props)


md3_list_spec = Md3ListType()
