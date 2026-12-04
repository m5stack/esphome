"""`md3_app_bar` — the Material 3 top app bar.

    - md3_app_bar:
        title: "Living room"
        variant: small            # small | medium | large
        leading:                  # optional icon button
          icon: "mdi:menu"
          on_click: [...]
        actions:                  # optional icon buttons
          - {icon: "mdi:magnify", on_click: [...]}
          - {icon: "mdi:cog"}

The bar is plain nested flex:

    small      64dp row: [leading] [title, grows] [actions]
    medium    112dp column: 64dp row [leading] [spacer, grows] [actions]
                            48dp row, title (headline small) bottom aligned
    large     152dp column: 64dp row [leading] [spacer, grows] [actions]
                            88dp row, title (headline medium) bottom aligned

The leading button and the actions are ordinary `md3_icon_button` widgets, so
their `on_click:` is wired by the normal LVGL trigger pass. The bar itself is a
surface; the buttons are the interaction targets.

M3 changes the app bar to surface-container + elevation 2 while the content
scrolls; scrolling depends on the screen around the bar, so `elevation:` is
offered as an option instead of guessed here.
"""

import json

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ACTIONS, CONF_ID, CONF_VARIANT
from esphome.cpp_generator import RawStatement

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
from ..lvgl.lvcode import lv_add
from ..lvgl.schemas import any_widget_schema, container_schema
from ..lvgl.widgets import WidgetType, widget_to_code
from ..lvgl.widgets.label import label_spec
from ..lvgl.widgets.obj import obj_spec
from . import CONF_ON_SURFACE, CONF_SURFACE, CONF_SURFACE_CONTAINER, get_tokens, motion
from .button import md3_icon_button_spec
from .elevation import CONF_ELEVATION, elevation, elevation_props
from .helpers import (
    add_style,
    apply_layout,
    disable_default_theme,
    drop_none,
    grow,
    make_child,
    make_widget,
    strip_theme,
    style,
)
from .typography import font

CONF_MD3_APP_BAR = "md3_app_bar"
CONF_LEADING = "leading"
CONF_TRAILING = "trailing"

SMALL = "small"
MEDIUM = "medium"
LARGE = "large"
VARIANTS = (SMALL, MEDIUM, LARGE)

# variant -> total height, title type role, height of the title row below the
# 64dp icon row (None means the title sits in the icon row)
HEIGHTS = {SMALL: 64, MEDIUM: 112, LARGE: 152}
TITLE_ROLES = {SMALL: "title_large", MEDIUM: "headline_small", LARGE: "headline_medium"}
TITLE_ROW_HEIGHTS = {SMALL: None, MEDIUM: 48, LARGE: 88}

ICON_ROW_HEIGHT = 64
SIDE_PAD = 8
TITLE_PAD = 12
TITLE_PAD_NO_LEADING = 8
TITLE_ROW_PAD = 16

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
ROW_END = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_END",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_END",
    CONF_PAD_ROW: 0,
}

# The icon button schema includes `icon`, the widget properties and the
# triggers; container_schema adds the generated id.
ICON_BUTTON_SCHEMA = container_schema(md3_icon_button_spec)

MD3_APP_BAR_SCHEMA = cv.Schema(
    {
        # The bar is created by the scaffold, so it needs a declared id to be
        # addressable from `lvgl.md3_app_bar.update` (the page title changes
        # when the selected page changes).
        cv.GenerateID(): cv.declare_id(obj_spec.w_type),
        cv.Required(CONF_TITLE): cv.string,
        cv.Optional(CONF_VARIANT, default=SMALL): cv.one_of(*VARIANTS, lower=True),
        cv.Optional(CONF_LEADING): ICON_BUTTON_SCHEMA,
        cv.Optional(CONF_ACTIONS): cv.ensure_list(ICON_BUTTON_SCHEMA),
        # anything that is not an icon button: a running clock, room
        # temperature, a connection badge. Lands right of the title.
        cv.Optional(CONF_TRAILING): any_widget_schema(),
        cv.Optional(CONF_ELEVATION, default=0): elevation,
    }
)


class Md3AppBarType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_APP_BAR,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_APP_BAR_SCHEMA,
            lv_name="obj",
            # the bar and its buttons are built once; visibility, position and
            # state change at run time, and so can the title
            modify_schema={cv.Optional(CONF_TITLE): cv.string},
        )

    def get_uses(self) -> tuple:
        return ("obj", "label", "button")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        variant = config[CONF_VARIANT]
        widget_id = config[CONF_ID].id
        motion.ensure_motion()
        add_lv_use("label", "button", TYPE_FLEX)

        strip_theme(var)
        disable_default_theme(var)
        config.setdefault("clickable", False)
        config.setdefault("scrollable", False)
        base_style = await style(
            f"md3_app_bar_{variant}",
            drop_none(
                {
                    "width": "lv_pct(100)",
                    "height": HEIGHTS[variant],
                    "radius": 0,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_all": 0,
                    "bg_color": tokens[CONF_SURFACE],
                    "bg_opa": 1.0,
                    "text_color": tokens[CONF_ON_SURFACE],
                    **elevation_props(tokens, config[CONF_ELEVATION]),
                }
            ),
        ).get_var()
        add_style(var, base_style)
        cg.add(motion.add_state_transition(base_style))
        scrolled = await style(
            f"md3_app_bar_{variant}_scrolled",
            {
                "bg_color": tokens[CONF_SURFACE_CONTAINER],
                "bg_opa": 1.0,
                **elevation_props(tokens, 2),
            },
        ).get_var()
        cg.add(motion.add_state_transition(scrolled))
        add_style(var, scrolled, "LV_STATE_SCROLLED")
        apply_layout(var, dict(COLUMN_START))

        icon_row = await make_child(
            var,
            f"{widget_id}_row",
            obj_spec,
            {
                "width": "lv_pct(100)",
                "height": ICON_ROW_HEIGHT,
                "radius": 0,
                "border_width": 0,
                "pad_left": SIDE_PAD,
                "pad_right": SIDE_PAD,
                "pad_top": 0,
                "pad_bottom": 0,
                "bg_opa": 0.0,
            },
        )
        apply_layout(icon_row, dict(ROW_CENTER))

        if leading := config.get(CONF_LEADING):
            await make_widget(
                icon_row,
                f"{widget_id}_leading",
                md3_icon_button_spec,
                leading,
                wid=leading.get(CONF_ID),
            )

        if variant == SMALL:
            title = await make_child(
                icon_row,
                f"{widget_id}_title",
                label_spec,
                self._title_props(
                    tokens, variant, config[CONF_TITLE], CONF_LEADING in config
                ),
            )
            grow(title, 1)
        else:
            # The icon row needs a flexible slot so the actions stay right.
            spacer = await make_child(
                icon_row,
                f"{widget_id}_spacer",
                obj_spec,
                {
                    "width": 0,
                    "height": 0,
                    "radius": 0,
                    "border_width": 0,
                    "bg_opa": 0.0,
                    "pad_all": 0,
                    "clickable": False,
                },
            )
            grow(spacer, 1)
            title_row = await make_child(
                var,
                f"{widget_id}_title_row",
                obj_spec,
                self._title_row_props(variant),
            )
            apply_layout(title_row, dict(ROW_END))
            await make_child(
                title_row,
                f"{widget_id}_title",
                label_spec,
                self._title_props(
                    tokens, variant, config[CONF_TITLE], CONF_LEADING in config
                ),
            )

        if trailing := config.get(CONF_TRAILING):
            trailing_row = await make_child(
                icon_row,
                f"{widget_id}_trailing",
                obj_spec,
                {
                    "width": "LV_SIZE_CONTENT",
                    "height": "LV_SIZE_CONTENT",
                    "radius": 0,
                    "border_width": 0,
                    "pad_all": 0,
                    "pad_column": 8,
                    "bg_opa": 0.0,
                    "clickable": False,
                    "scrollable": False,
                },
            )
            apply_layout(trailing_row, dict(ROW_CENTER))
            for entry in trailing:
                w_type, w_config = next(iter(entry.items()))
                await widget_to_code(w_config, w_type, trailing_row)

        if actions := config.get(CONF_ACTIONS):
            actions_row = await make_child(
                icon_row,
                f"{widget_id}_actions",
                obj_spec,
                self._actions_props(),
            )
            apply_layout(actions_row, dict(ROW_CENTER))
            for index, action in enumerate(actions):
                await make_widget(
                    actions_row,
                    f"{widget_id}_action_{index}",
                    md3_icon_button_spec,
                    action,
                    wid=action.get(CONF_ID),
                )

    async def to_code(self, w, config: dict) -> None:
        """Set the title label, which is also how a page switch renames the bar."""

        if (title := config.get(CONF_TITLE)) is None:
            return
        widget = config.get(CONF_ID)
        # Creation already set the text through the label properties; only an
        # update action (which carries a list of `{id: ...}` entries) needs to
        # generate a call.
        if not isinstance(widget, list):
            return
        for entry in widget:
            if isinstance(entry, dict):
                entry = entry.get(CONF_ID, entry)
            name = getattr(entry, "id", entry)
            lv_add(
                RawStatement(f"lv_label_set_text({name}_title, {json.dumps(title)});")
            )

    @staticmethod
    def _title_props(tokens: dict, variant: str, title: str, has_leading: bool) -> dict:
        props = {
            "text": title,
            "text_color": tokens[CONF_ON_SURFACE],
            "text_font": font(tokens, TITLE_ROLES[variant])
            or font(tokens, "title_large"),
            "pad_left": TITLE_PAD if has_leading else TITLE_PAD_NO_LEADING,
            "pad_right": 8,
        }
        if variant == SMALL:
            props["text_align"] = "LEFT"
        else:
            # the title label fills the title row so it starts on the 16dp inset
            props.update(width="lv_pct(100)", pad_left=0, pad_right=0)
        return drop_none(props)

    @staticmethod
    def _title_row_props(variant: str) -> dict:
        return {
            "width": "lv_pct(100)",
            "height": TITLE_ROW_HEIGHTS[variant],
            "radius": 0,
            "border_width": 0,
            "pad_left": TITLE_ROW_PAD,
            "pad_right": TITLE_ROW_PAD,
            "pad_top": 0,
            "pad_bottom": TITLE_ROW_PAD,
            "bg_opa": 0.0,
        }

    @staticmethod
    def _actions_props() -> dict:
        return {
            # size to the icon buttons: a bare lv_obj defaults to 130x130,
            # which would leave a gap between the last action and the edge
            "width": "LV_SIZE_CONTENT",
            "height": "LV_SIZE_CONTENT",
            "radius": 0,
            "border_width": 0,
            "pad_all": 0,
            # 40dp visuals + 8dp gap = the 48dp centre-to-centre spacing M3
            # gives app bar actions
            "pad_column": 8,
            "bg_opa": 0.0,
            "clickable": False,
            "scrollable": False,
        }


md3_app_bar_spec = Md3AppBarType()
