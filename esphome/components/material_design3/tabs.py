"""`md3_tabs` — Material 3 primary tabs.

    - md3_tabs:
        id: pages
        active_tab: 0
        tabs:
          - name: "Overview"
            widgets:
              - md3_card: {...}
          - name: "Controls"
            widgets:
              - md3_checkbox: {...}

The widget *is* an LVGL tabview, so `lvgl.tabview.select`,
`lvgl.md3_tabs.update` (`selected`) and the `on_value:` trigger work as they do
for `tabview:`. Python adds the M3 skin and builds the pages:

* 48dp tab bar on surface, 1dp outline-variant divider, label-large labels
* primary label + 3dp primary bottom indicator on the active tab
* 8 %/10 % on-surface state layers on hover and press
* each page is a 24dp padded, scrolling column that starts on the surface

The `tabs:` entries are the same container config a tabview page uses (`name:`,
optional object properties, `widgets:`), so a page can still opt out of the
default column with its own `layout:`.
"""

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_NAME
from esphome.cpp_generator import RawStatement

from ..lvgl import widgets as lvgl_widgets
from ..lvgl.defines import (
    CONF_FLEX_ALIGN_CROSS,
    CONF_FLEX_ALIGN_MAIN,
    CONF_FLEX_ALIGN_TRACK,
    CONF_FLEX_FLOW,
    CONF_LAYOUT,
    CONF_MAIN,
    CONF_PAD_ROW,
    CONF_TABS,
    TYPE_FLEX,
    add_lv_use,
    literal,
)
from ..lvgl.lvcode import LocalVariable, lv, lv_assign, lv_expr, lv_Pvariable
from ..lvgl.schemas import container_schema
from ..lvgl.types import lv_obj_t
from ..lvgl.widgets import Widget, WidgetType, add_widgets
from ..lvgl.widgets.obj import obj_spec
from ..lvgl.widgets.tabview import lv_tab_t, tabview_spec
from . import (
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE_VARIANT,
    CONF_PRIMARY,
    CONF_SURFACE,
    get_tokens,
    motion,
)
from .dpi import dp
from .helpers import (
    add_style,
    disable_default_theme,
    focus_enabled,
    focus_ring,
    strip_theme,
    style,
)
from .typography import font

CONF_MD3_TABS = "md3_tabs"
# "selected" is an LVGL part name, so the tab index uses its own key.
CONF_ACTIVE_TAB = "active_tab"
CONF_SCROLLABLE = "scrollable"
CONF_SWIPE = "swipe"

BAR_HEIGHT = 48
INDICATOR = 3
PAGE_PAD = 24
PAGE_GAP = 16

TAB_SCHEMA = container_schema(
    obj_spec,
    {
        cv.Required(CONF_NAME): cv.string,
        cv.GenerateID(): cv.declare_id(lv_tab_t),
    },
)

MD3_TABS_SCHEMA = cv.Schema(
    {
        cv.Required(CONF_TABS): cv.ensure_list(TAB_SCHEMA),
        cv.Optional(CONF_ACTIVE_TAB, default=0): cv.int_range(min=0),
        cv.Optional(CONF_SCROLLABLE, default=False): cv.boolean,
        cv.Optional(CONF_SWIPE, default=True): cv.boolean,
    }
)

PAGE_COLUMN = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_START",
    CONF_PAD_ROW: PAGE_GAP,
}


class Md3TabsType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_TABS,
            tabview_spec.w_type,
            (CONF_MAIN,),
            MD3_TABS_SCHEMA,
            lv_name="tabview",
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("tabview", "buttonmatrix", "button", "label", TYPE_FLEX)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        add_lv_use("tabview", "buttonmatrix", "button", "label", TYPE_FLEX)
        strip_theme(var)
        disable_default_theme(var)
        # `remove_style_all` also drops the layout the tabview constructor put
        # on its own object, so re-apply the top tab-bar arrangement.
        lv.tabview_set_tab_bar_position(var, literal("LV_DIR_TOP"))
        add_style(
            var,
            await style(
                "md3_tabs",
                {
                    "width": "lv_pct(100)",
                    "height": "lv_pct(100)",
                    "radius": 0,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_all": 0,
                    "bg_color": tokens[CONF_SURFACE],
                    "bg_opa": 1.0,
                    "text_color": tokens[CONF_ON_SURFACE],
                },
            ).get_var(),
        )

    async def to_code(self, w, config: dict) -> None:
        # Update actions run to_code on ESPHome 2026.10; only the creation
        # config carries the tab definitions.
        if CONF_TABS not in config:
            return
        tokens = get_tokens()
        motion.ensure_motion()
        tab_defs = config[CONF_TABS]
        lv.tabview_set_tab_bar_size(w.obj, BAR_HEIGHT)

        for tab_conf in tab_defs:
            tab_id = tab_conf[CONF_ID]
            tab_obj = lv_Pvariable(lv_tab_t, tab_id)
            lv_assign(tab_obj, lv_expr.tabview_add_tab(w.obj, tab_conf[CONF_NAME]))
            page_conf = {
                "width": "lv_pct(100)",
                "height": "lv_pct(100)",
                "radius": 0,
                "border_width": 0,
                "shadow_width": 0,
                "pad_all": PAGE_PAD,
                "bg_opa": 0.0,
                "text_color": tokens[CONF_ON_SURFACE],
                **tab_conf,
            }
            page_conf.setdefault(CONF_LAYOUT, dict(PAGE_COLUMN))
            tab_widget = Widget.create(tab_id, tab_obj, obj_spec, page_conf)
            await lvgl_widgets.set_obj_properties(tab_widget, page_conf)
            await add_widgets(tab_widget, page_conf)

        motion.ensure_motion()
        with LocalVariable(
            "md3_tab_bar", lv_obj_t, lv_expr.tabview_get_tab_bar(w.obj)
        ) as tab_bar_var:
            add_style(
                tab_bar_var,
                await style(
                    "md3_tab_bar",
                    {
                        "width": "lv_pct(100)",
                        "height": BAR_HEIGHT,
                        "radius": 0,
                        "border_width": 1,
                        "border_side": "bottom",
                        "border_color": tokens[CONF_OUTLINE_VARIANT],
                        "border_opa": 1.0,
                        "shadow_width": 0,
                        "pad_all": 0,
                        "bg_color": tokens[CONF_SURFACE],
                        "bg_opa": 1.0,
                    },
                ).get_var(),
            )

        if config.get(CONF_SCROLLABLE):
            tab_bar = lv_expr.tabview_get_tab_bar(w.obj)
            cg.add(
                RawStatement(
                    f"lv_obj_set_scroll_dir({tab_bar}, LV_DIR_HOR); "
                    f"lv_obj_set_scrollbar_mode({tab_bar}, LV_SCROLLBAR_MODE_OFF);"
                )
            )

        if not config.get(CONF_SWIPE, True):
            content = lv_expr.tabview_get_content(w.obj)
            cg.add(
                RawStatement(f"lv_obj_clear_flag({content}, LV_OBJ_FLAG_SCROLLABLE);")
            )

        indicator_name = f"md3_tab_indicator_{w.obj}"
        cg.add(
            RawStatement(
                f"""lv_obj_t * {indicator_name} = lv_obj_create({lv_expr.tabview_get_tab_bar(w.obj)});
lv_obj_remove_style_all({indicator_name});
lv_obj_add_flag({indicator_name}, LV_OBJ_FLAG_FLOATING);
lv_obj_add_flag({indicator_name}, LV_OBJ_FLAG_IGNORE_LAYOUT);
lv_obj_set_size({indicator_name}, 0, {motion.dp(INDICATOR)});
lv_obj_set_style_bg_color({indicator_name}, lv_color_hex({tokens[CONF_PRIMARY]}), 0);
lv_obj_set_style_bg_opa({indicator_name}, LV_OPA_COVER, 0);
lv_obj_set_style_radius({indicator_name}, 2, 0);
lv_obj_set_style_border_width({indicator_name}, 0, 0);
lv_obj_set_style_shadow_width({indicator_name}, 0, 0);
lv_obj_set_style_pad_all({indicator_name}, 0, 0);
lv_obj_update_layout({w.obj});
material_design3::motion::tab_indicator_to({w.obj}, {indicator_name}, 0, {motion.curve(motion.EMPHASIZED_DECELERATE)});
lv_obj_add_event_cb({w.obj}, [](lv_event_t * e) {{
  material_design3::motion::tab_indicator_to(static_cast<lv_obj_t *>(lv_event_get_current_target(e)), static_cast<lv_obj_t *>(lv_event_get_user_data(e)), {motion.TAB_DURATION}, {motion.curve(motion.EMPHASIZED_DECELERATE)});
}}, LV_EVENT_VALUE_CHANGED, {indicator_name});"""
            )
        )

        base = await style(
            "md3_tab_item",
            {
                "radius": 0,
                "border_width": 0,
                "shadow_width": 0,
                "pad_all": 0,
                "bg_opa": 0.0,
                "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                "text_font": font(tokens, "label_large"),
            },
        ).get_var()
        cg.add(motion.add_state_transition(base))
        checked = await style(
            "md3_tab_item_checked",
            {
                "bg_opa": 0.0,
                "text_color": tokens[CONF_PRIMARY],
            },
        ).get_var()
        cg.add(motion.add_state_transition(checked))
        hovered = await style(
            "md3_tab_item_hovered",
            {"bg_color": tokens[CONF_ON_SURFACE], "bg_opa": 0.08},
        ).get_var()
        cg.add(motion.add_state_transition(hovered))
        pressed = await style(
            "md3_tab_item_pressed",
            {"bg_color": tokens[CONF_ON_SURFACE], "bg_opa": 0.10},
        ).get_var()
        cg.add(motion.add_state_transition(pressed))
        for index in range(len(tab_defs)):
            with LocalVariable(
                f"md3_tab_button_{index}",
                lv_obj_t,
                lv_expr.tabview_get_tab_button(w.obj, index),
            ) as button:
                add_style(button, base)
                add_style(button, checked, "LV_STATE_CHECKED")
                add_style(button, hovered, "LV_STATE_HOVERED")
                add_style(button, pressed, "LV_STATE_PRESSED")
                if config.get(CONF_SCROLLABLE):
                    lv.obj_set_flex_grow(button, 0)
                    lv.obj_set_width(button, literal("LV_SIZE_CONTENT"))
                    lv.obj_set_style_pad_left(button, dp(16), 0)
                    lv.obj_set_style_pad_right(button, dp(16), 0)
                if focus_enabled(tokens):
                    ring = focus_ring(tokens[CONF_PRIMARY])
                    for state in ("FOCUSED", "FOCUS_KEY"):
                        add_style(
                            button,
                            await style("md3_tab_item_focus", ring).get_var(),
                            f"LV_STATE_{state}",
                        )

        with LocalVariable(
            "md3_tab_content", lv_obj_t, lv_expr.tabview_get_content(w.obj)
        ) as content:
            add_style(
                content,
                await style(
                    "md3_tab_content",
                    {
                        "radius": 0,
                        "border_width": 0,
                        "shadow_width": 0,
                        "pad_all": 0,
                        "bg_opa": 0.0,
                    },
                ).get_var(),
            )

        lv.tabview_set_act(w.obj, config[CONF_ACTIVE_TAB], literal("LV_ANIM_OFF"))


md3_tabs_spec = Md3TabsType()
