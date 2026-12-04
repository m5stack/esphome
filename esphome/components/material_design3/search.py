"""`md3_search` — a Material 3 search bar + full-screen search view.

    - md3_search:
        id: search
        view_id: search_view
        placeholder: "Search settings"
        suggestions:
          - headline: "Wi-Fi"
            supporting: "Network"
            leading_icon: "mdi:wifi"
            on_click: [...]
          - {headline: "Bluetooth", leading_icon: "mdi:bluetooth"}

The inline part is the M3 search bar: a 56dp full-radius pill on
surface-container-high, elevation 3, with a 24dp leading search icon and
body-large on-surface-variant hint. Tapping it opens the full-screen search
view:

* surface-container-low background
* 72dp header: 24dp back icon, body-large on-surface input, 1dp outline divider
* suggestion/result list using the normal `md3_list` item anatomy
* `close`/back and selecting a suggestion dismiss the view

The view is created as a screen-level overlay, so it is not clipped by the
page that holds the bar. Give it an id with `view_id:` to drive it from
automations; otherwise it still opens and closes from the bar and header:

    - lvgl.obj.update: {id: search_view, hidden: false}

`on_value:` is forwarded to the search input and has the normal textarea
trigger arguments, so typed text can drive application results. The component
does not filter suggestions itself: they are a static suggestion/result list.
"""

from esphome import automation
from esphome.automation import StatelessLambdaAction
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_ON_VALUE, CONF_TEXT
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import CONF_MAIN, TYPE_FLEX, add_lv_use, literal
from ..lvgl.lvcode import LambdaContext, lv, lv_add, lv_expr
from ..lvgl.schemas import automation_schema, container_schema
from ..lvgl.types import lv_obj_t
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.label import label_spec
from ..lvgl.widgets.obj import obj_spec
from ..lvgl.widgets.textarea import textarea_spec
from . import (
    CONF_FONT_ICON,
    CONF_ON_PRIMARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE,
    CONF_PRIMARY,
    CONF_PRIMARY_CONTAINER,
    CONF_SURFACE_CONTAINER_HIGH,
    CONF_SURFACE_CONTAINER_LOW,
    get_state,
    get_tokens,
    motion,
)
from .button import md3_icon_button_spec
from .containment import md3_list_item_spec, md3_list_spec
from .elevation import elevation_props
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
from .icons import ICONS
from .typography import font

CONF_MD3_SEARCH = "md3_search"
CONF_PLACEHOLDER = "placeholder"
CONF_SUGGESTIONS = "suggestions"
CONF_VIEW_ID = "view_id"

BAR_HEIGHT = 56
BAR_RADIUS = 28
BAR_PAD = 16
HEADER_HEIGHT = 72
HEADER_PAD = 8
INPUT_HEIGHT = 56

# The search input is a textarea; reuse the LVGL trigger schema so `on_value:`
# has exactly the normal textarea trigger arguments.
_TEXTAREA_TRIGGERS = automation_schema(textarea_spec.w_type)
_ON_VALUE_SCHEMA = next(
    validator
    for key, validator in _TEXTAREA_TRIGGERS.items()
    if getattr(key, "schema", None) == CONF_ON_VALUE
)

BAR_ROW = {
    "type": "flex",
    "flex_flow": "LV_FLEX_FLOW_ROW",
    "flex_align_main": "LV_FLEX_ALIGN_START",
    "flex_align_cross": "LV_FLEX_ALIGN_CENTER",
    "flex_align_track": "LV_FLEX_ALIGN_CENTER",
    "pad_column": 16,
}
HEADER_ROW = {
    "type": "flex",
    "flex_flow": "LV_FLEX_FLOW_ROW",
    "flex_align_main": "LV_FLEX_ALIGN_START",
    "flex_align_cross": "LV_FLEX_ALIGN_CENTER",
    "flex_align_track": "LV_FLEX_ALIGN_CENTER",
    "pad_column": HEADER_PAD,
}
VIEW_COLUMN = {
    "type": "flex",
    "flex_flow": "LV_FLEX_FLOW_COLUMN",
    "flex_align_main": "LV_FLEX_ALIGN_START",
    "flex_align_cross": "LV_FLEX_ALIGN_START",
    "flex_align_track": "LV_FLEX_ALIGN_START",
    "pad_row": 0,
}

MD3_SEARCH_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_PLACEHOLDER, default="Search"): cv.string,
        cv.Optional(CONF_SUGGESTIONS): cv.ensure_list(
            container_schema(md3_list_item_spec)
        ),
        cv.Optional(CONF_ON_VALUE): _ON_VALUE_SCHEMA,
        cv.Optional(CONF_VIEW_ID): cv.declare_id(lv_obj_t),
    }
)


class Md3SearchType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_SEARCH,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_SEARCH_SCHEMA,
            lv_name="obj",
            # the bar and the screen-level view are built once
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("obj", "label", "button", "textarea")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        widget_id = config[CONF_ID].id
        # The trigger belongs to the header textarea, not to the bar itself;
        # leaving it on the bar would make the standard trigger pass wire the
        # same trigger id twice.
        on_value = config.pop(CONF_ON_VALUE, None)
        add_lv_use("label", "button", "textarea", TYPE_FLEX)
        strip_theme(var)
        disable_default_theme(var)

        config.setdefault("clickable", True)
        config.setdefault("scrollable", False)
        add_style(
            var,
            await style(
                "md3_search_bar",
                {
                    "width": "lv_pct(100)",
                    "max_width": 720,
                    "height": BAR_HEIGHT,
                    "radius": BAR_RADIUS,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_left": BAR_PAD,
                    "pad_right": BAR_PAD,
                    "pad_top": 0,
                    "pad_bottom": 0,
                    "bg_color": tokens[CONF_SURFACE_CONTAINER_HIGH],
                    "bg_opa": 1.0,
                    "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                    "text_font": font(tokens, "body_large"),
                    **elevation_props(tokens, 3),
                },
            ).get_var(),
        )
        apply_layout(var, dict(BAR_ROW))

        await make_child(
            var,
            f"{widget_id}_leading",
            label_spec,
            drop_none(
                {
                    CONF_TEXT: ICONS["mdi:magnify"],
                    "text_font": tokens.get(CONF_FONT_ICON),
                    "text_color": tokens[CONF_ON_SURFACE],
                }
            ),
        )
        hint = await make_child(
            var,
            f"{widget_id}_hint",
            label_spec,
            drop_none(
                {
                    CONF_TEXT: config[CONF_PLACEHOLDER],
                    "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                    "text_font": font(tokens, "body_large"),
                }
            ),
        )
        grow(hint, 1)

        # The view is a screen child, not a child of the bar: it must not be
        # clipped to the page that holds the search bar.
        view_conf = {
            "width": "lv_pct(100)",
            "height": "lv_pct(100)",
            "radius": 0,
            "border_width": 0,
            "shadow_width": 0,
            "pad_all": 0,
            "bg_color": tokens[CONF_SURFACE_CONTAINER_LOW],
            "bg_opa": 1.0,
            "text_color": tokens[CONF_ON_SURFACE],
            "scrollable": True,
            "clickable": True,
        }
        view_widget = await make_widget(
            lv_expr.obj_get_screen(var),
            f"{widget_id}_view",
            obj_spec,
            view_conf,
            wid=config.get(CONF_VIEW_ID),
            strip=True,
        )
        view = view_widget.obj
        get_state().search_views[widget_id] = view
        lv.obj_add_flag(view, literal("LV_OBJ_FLAG_HIDDEN"))
        apply_layout(view, dict(VIEW_COLUMN))

        header = await make_child(
            view,
            f"{widget_id}_header",
            obj_spec,
            {
                "width": "lv_pct(100)",
                "height": HEADER_HEIGHT,
                "radius": 0,
                "border_width": 1,
                "border_side": "bottom",
                "border_color": tokens[CONF_OUTLINE],
                "border_opa": 1.0,
                "shadow_width": 0,
                "pad_left": HEADER_PAD,
                "pad_right": HEADER_PAD,
                "pad_top": 0,
                "pad_bottom": 0,
                "bg_opa": 0.0,
            },
        )
        apply_layout(header, dict(HEADER_ROW))

        back = await make_widget(
            header,
            f"{widget_id}_back",
            md3_icon_button_spec,
            {"variant": "standard", "icon": ICONS["mdi:arrow-left"]},
        )
        cg.add(
            RawStatement(
                f"""lv_obj_add_event_cb({back.obj}, [](lv_event_t * e) {{
  material_design3::motion::overlay_hide(static_cast<lv_obj_t *>(lv_event_get_user_data(e)), 0, {motion.dp(motion.OVERLAY_OFFSET)}, {motion.OVERLAY_OUT_DURATION}, {motion.curve(motion.EMPHASIZED_ACCELERATE)});
}}, LV_EVENT_CLICKED, {view});"""
            )
        )

        input_conf = {
            "one_line": True,
            "placeholder_text": config[CONF_PLACEHOLDER],
            "width": 0,
            "height": INPUT_HEIGHT,
            "scrollable": False,
        }
        if on_value is not None:
            input_conf[CONF_ON_VALUE] = on_value
        input_widget = await make_widget(
            header,
            f"{widget_id}_input",
            textarea_spec,
            input_conf,
            strip=True,
        )
        input_obj = input_widget.obj
        grow(input_obj, 1)
        add_style(
            input_obj,
            await style(
                "md3_search_input",
                {
                    "radius": 0,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_left": 8,
                    "pad_right": 8,
                    "pad_top": 14,
                    "pad_bottom": 14,
                    "bg_opa": 0.0,
                    "text_color": tokens[CONF_ON_SURFACE],
                    "text_font": font(tokens, "body_large"),
                },
            ).get_var(),
        )
        add_style(
            input_obj,
            await style(
                "md3_search_placeholder",
                {
                    "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                    "text_font": font(tokens, "body_large"),
                },
            ).get_var(),
            "LV_PART_TEXTAREA_PLACEHOLDER",
        )
        add_style(
            input_obj,
            await style(
                "md3_search_cursor",
                {"bg_color": tokens[CONF_PRIMARY], "bg_opa": 1.0},
            ).get_var(),
            "LV_PART_CURSOR",
        )
        add_style(
            input_obj,
            await style(
                "md3_search_selected",
                {
                    "bg_color": tokens[CONF_PRIMARY_CONTAINER],
                    "bg_opa": 1.0,
                    "text_color": tokens[CONF_ON_PRIMARY_CONTAINER],
                },
            ).get_var(),
            "LV_PART_SELECTED",
        )

        suggestions = config.get(CONF_SUGGESTIONS)
        if suggestions is not None:
            list_widget = await make_widget(
                view,
                f"{widget_id}_suggestions",
                md3_list_spec,
                {"variant": "plain", "dividers": False, "items": suggestions},
            )
            # A tap on any suggestion closes the search view. `EVENT_BUBBLE`
            # lets the list-level callback see its children's CLICKED events;
            # the item's own on_click still runs normally.
            lv.obj_add_flag(list_widget.obj, literal("LV_OBJ_FLAG_EVENT_BUBBLE"))
            cg.add(
                RawStatement(
                    f"""lv_obj_add_event_cb({list_widget.obj}, [](lv_event_t * e) {{
  material_design3::motion::overlay_hide(static_cast<lv_obj_t *>(lv_event_get_user_data(e)), 0, {motion.dp(motion.OVERLAY_OFFSET)}, {motion.OVERLAY_OUT_DURATION}, {motion.curve(motion.EMPHASIZED_ACCELERATE)});
}}, LV_EVENT_CLICKED, {view});"""
                )
            )

        cg.add(
            RawStatement(
                f"""lv_obj_add_event_cb({var}, [](lv_event_t * e) {{
  material_design3::motion::overlay_show(static_cast<lv_obj_t *>(lv_event_get_user_data(e)), 0, {motion.dp(motion.OVERLAY_OFFSET)}, {motion.OVERLAY_IN_DURATION}, {motion.curve(motion.EMPHASIZED_DECELERATE)});
}}, LV_EVENT_CLICKED, {view});"""
            )
        )


md3_search_spec = Md3SearchType()


SEARCH_ACTION_SCHEMA = cv.maybe_simple_value(
    {cv.Required(CONF_ID): cv.use_id(lv_obj_t)},
    key=CONF_ID,
)


def _search_view(config: dict):
    view = get_state().search_views.get(config[CONF_ID].id)
    if view is None:
        raise cv.Invalid("md3_search action requires an existing md3_search id")
    return view


@automation.register_action(
    "lvgl.md3_search.show",
    StatelessLambdaAction,
    SEARCH_ACTION_SCHEMA,
    synchronous=True,
)
async def search_show_to_code(config, action_id, template_arg, args):
    view = _search_view(config)
    async with LambdaContext(args, where=action_id) as context:
        lv_add(motion.overlay_show(f"{view}"))
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())


@automation.register_action(
    "lvgl.md3_search.hide",
    StatelessLambdaAction,
    SEARCH_ACTION_SCHEMA,
    synchronous=True,
)
async def search_hide_to_code(config, action_id, template_arg, args):
    view = _search_view(config)
    async with LambdaContext(args, where=action_id) as context:
        lv_add(motion.overlay_hide(f"{view}"))
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())
