r"""`md3_scaffold` — the Material 3 app skeleton.

    - md3_scaffold:
        id: app
        app_bar:
          title: "Living room"
        navigation:
          variant: rail            # rail (landscape) | bar (portrait)
          destinations:
            - {id: nav_home, label: "Home", icon: "mdi:home", active: true}
        fab:
          icon: "mdi:plus"
          on_click: [...]
        widgets:                   # body content
          - md3_card: {...}

Layout is plain nested flex, exactly as M3 describes the scaffold:

    root      row (rail) / column (bar)
    +-- navigation   rail: 80dp wide, full height
    |                bar:  full width, 80dp high
    +-- content      fills the remaining space, column
        +-- top app bar   64dp
        +-- body          fills the rest, 16dp padding, 16dp row gap,
                          scrollable - the `widgets:` of the scaffold land here

Because percentage sizes resolve against the *padded* content box, the scaffold
itself has no padding: the insets are the vertical/horizontal space the
navigation and the app bar take in the flex flow, and the body carries the
16dp M3 padding. The FAB cannot participate in a flex flow, so it is created as
a floating child of the body and positioned from the body's size whenever it
changes.
"""

from esphome import automation
from esphome.automation import StatelessLambdaAction
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_VARIANT
from esphome.core import ID
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import (
    ALIGN_ALIGNMENTS,
    CONF_ALIGN,
    CONF_FLEX_ALIGN_CROSS,
    CONF_FLEX_ALIGN_MAIN,
    CONF_FLEX_ALIGN_TRACK,
    CONF_FLEX_FLOW,
    CONF_LAYOUT,
    CONF_MAIN,
    CONF_PAD_ROW,
    TYPE_FLEX,
    add_lv_use,
    literal,
)
from ..lvgl.lvcode import LambdaContext, lv, lv_add
from ..lvgl.schemas import container_schema
from ..lvgl.widgets import WidgetType, get_widget_map, get_widgets
from ..lvgl.widgets.obj import obj_spec
from . import (
    CONF_FONT_BODY_MEDIUM,
    CONF_ON_SURFACE,
    CONF_SURFACE,
    get_state,
    get_tokens,
)
from .app_bar import MD3_APP_BAR_SCHEMA, md3_app_bar_spec
from .button import FAB_SIZE, md3_button_spec
from .dpi import dp
from .helpers import (
    add_style,
    apply_layout,
    disable_default_theme,
    grow,
    make_child,
    make_widget,
    strip_theme,
    style,
)
from .nav_rail import BAR, MD3_NAV_RAIL_SCHEMA, RAIL, apply_variant, md3_nav_rail_spec
from .status_bar import md3_status_bar_spec

CONF_MD3_SCAFFOLD = "md3_scaffold"
CONF_APP_BAR = "app_bar"
CONF_STATUS_BAR = "status_bar"
CONF_NAVIGATION = "navigation"
CONF_FAB = "fab"
CONF_WIDGETS = "widgets"

BODY_PAD = 16

# Layout options bypass the style validators, so they are pre-mapped here.
ROOT_ROW = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
    CONF_PAD_ROW: 0,
}
ROOT_COLUMN = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
    CONF_PAD_ROW: 0,
}
COLUMN_START = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_START",
    CONF_PAD_ROW: 0,
}
APP_BAR_SCHEMA = MD3_APP_BAR_SCHEMA

NAVIGATION_SCHEMA = MD3_NAV_RAIL_SCHEMA.extend(
    {cv.Optional(CONF_ALIGN): ALIGN_ALIGNMENTS.one_of}
)

FAB_SCHEMA = container_schema(md3_button_spec)

MD3_SCAFFOLD_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_STATUS_BAR): container_schema(md3_status_bar_spec),
        cv.Optional(CONF_APP_BAR): APP_BAR_SCHEMA,
        cv.Optional(CONF_NAVIGATION): NAVIGATION_SCHEMA,
        cv.Optional(CONF_FAB): FAB_SCHEMA,
    }
)


def _root_props(tokens: dict) -> dict:
    return {
        "radius": 0,
        "border_width": 0,
        "width": "lv_pct(100)",
        "height": "lv_pct(100)",
        "pad_all": 0,
        "bg_color": tokens[CONF_SURFACE],
        "bg_opa": 1.0,
        "text_color": tokens[CONF_ON_SURFACE],
        "text_font": tokens.get(CONF_FONT_BODY_MEDIUM),
    }


class Md3ScaffoldType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_SCAFFOLD,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_SCAFFOLD_SCHEMA,
            lv_name="obj",
        )

    def get_uses(self) -> tuple:
        return ("obj", "label", "button")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        widget_id = config[CONF_ID].id
        navigation = config.get(CONF_NAVIGATION)
        nav_variant = navigation[CONF_VARIANT] if navigation else None
        add_lv_use("label", "button", TYPE_FLEX)

        strip_theme(var)
        disable_default_theme(var)
        add_style(var, await style("md3_scaffold", _root_props(tokens)).get_var())
        apply_layout(var, dict(ROOT_ROW if nav_variant == RAIL else ROOT_COLUMN))

        async def make_content():
            content_obj = await make_child(
                var, f"{widget_id}_content", obj_spec, self._content_props(nav_variant)
            )
            grow(content_obj, 1)
            return content_obj

        # The navigation bar goes last so it ends up below the content; the rail
        # goes first so it ends up left of it.
        content = await make_content() if nav_variant == BAR else None
        if navigation:
            await make_widget(
                var, f"{widget_id}_navigation", md3_nav_rail_spec, navigation
            )
        if content is None:
            content = await make_content()

        if status_bar := config.get(CONF_STATUS_BAR):
            await make_widget(
                content,
                f"{widget_id}_status_bar",
                md3_status_bar_spec,
                status_bar,
            )

        app_bar_obj = None
        if app_bar := config.get(CONF_APP_BAR):
            app_bar_widget = await make_widget(
                content,
                f"{widget_id}_app_bar",
                md3_app_bar_spec,
                app_bar,
                wid=app_bar.get(CONF_ID),
            )
            app_bar_obj = app_bar_widget.obj

        body = await make_child(
            content, f"{widget_id}_body", obj_spec, self._body_props()
        )
        grow(body, 1)

        fab_obj = None
        if fab := config.get(CONF_FAB):
            fab_conf = dict(fab)
            fab_conf["variant"] = "fab_extended" if fab.get("text") else "fab"
            fab_widget = await make_widget(
                body, f"{widget_id}_fab", md3_button_spec, fab_conf
            )
            fab_obj = fab_widget.obj
            lv.obj_add_flag(fab_obj, literal("LV_OBJ_FLAG_FLOATING"))

        if app_bar_obj is not None:
            cg.add(
                RawStatement(
                    f"""lv_obj_add_event_cb({body}, [](lv_event_t * e) {{
  auto *body = static_cast<lv_obj_t *>(lv_event_get_current_target(e));
  auto *app_bar = static_cast<lv_obj_t *>(lv_event_get_user_data(e));
  if (lv_obj_get_scroll_y(body) > 0) {{
    lv_obj_add_state(app_bar, LV_STATE_SCROLLED);
  }} else {{
    lv_obj_remove_state(app_bar, LV_STATE_SCROLLED);
  }}
}}, LV_EVENT_SCROLL, {app_bar_obj});"""
                )
            )

        get_state().bodies[widget_id] = (body, fab_obj)

    @staticmethod
    def _content_props(nav_variant: str | None) -> dict:
        # Main axis is filled by flex_grow; only the cross axis gets 100 %.
        props = {
            "radius": 0,
            "border_width": 0,
            "pad_all": 0,
            "bg_opa": 0.0,
            CONF_LAYOUT: dict(COLUMN_START),
        }
        if nav_variant == BAR or nav_variant is None:
            props["width"] = "lv_pct(100)"
        else:
            props["height"] = "lv_pct(100)"
        return props

    @staticmethod
    def _body_props() -> dict:
        return {
            "radius": 0,
            "border_width": 0,
            "width": "lv_pct(100)",
            "pad_all": BODY_PAD,
            "pad_row": BODY_PAD,
            "bg_opa": 0.0,
            CONF_LAYOUT: dict(COLUMN_START),
        }

    async def to_code(self, w, config: dict) -> None:
        """Move the scaffold's `widgets:` into the body and place the FAB.

        The scaffold's own children are the decorations; the widgets the user
        wrote belong in the body, which sits below the app bar and next to the
        navigation, so they are reparented once the whole tree exists.
        """

        # Update actions run to_code on ESPHome 2026.10 and carry a list of ids,
        # not the single ID a creation config has.
        if not isinstance(config.get(CONF_ID), ID):
            return
        body, fab = get_state().bodies.pop(config[CONF_ID].id, (None, None))
        if body is None:
            return
        statements = []
        widget_map = get_widget_map()
        for entry in config.get(CONF_WIDGETS, ()):
            w_conf = next(iter(entry.values()))
            child = widget_map.get(w_conf[CONF_ID])
            if child is None:
                child = widget_map.get(w_conf[CONF_ID].id)
            if child is not None:
                statements.append(f"lv_obj_set_parent({child.obj}, {body});")
        if fab is not None:
            statements += [
                (
                    f"static auto md3_place = [](lv_obj_t * body, lv_obj_t * fab) {{"
                    f" lv_obj_set_pos(fab,"
                    f" lv_obj_get_content_width(body) - {dp(FAB_SIZE)} - {dp(BODY_PAD)},"
                    f" lv_obj_get_content_height(body) - {dp(FAB_SIZE)} - {dp(BODY_PAD)});"
                    f" }};"
                ),
                (
                    f"lv_obj_add_event_cb({body}, [](lv_event_t * e) {{"
                    " md3_place(static_cast<lv_obj_t *>(lv_event_get_current_target(e)),"
                    f" {fab}); }}, LV_EVENT_SIZE_CHANGED, nullptr);"
                ),
                f"md3_place({body}, {fab});",
                f"lv_obj_move_foreground({fab});",
            ]
        if statements:
            cg.add(RawStatement("\n  ".join(statements)))


md3_scaffold_spec = Md3ScaffoldType()


SET_NAVIGATION_VARIANT_SCHEMA = cv.Schema(
    {
        cv.Required(CONF_ID): cv.use_id(obj_spec.w_type),
        cv.Required(CONF_VARIANT): cv.one_of(RAIL, BAR, lower=True),
    }
)


@automation.register_action(
    "lvgl.md3_scaffold.set_navigation_variant",
    StatelessLambdaAction,
    SET_NAVIGATION_VARIANT_SCHEMA,
    synchronous=True,
)
async def scaffold_set_navigation_variant(config, action_id, template_arg, args):
    """Move an existing scaffold between the bar (portrait) and rail (landscape)
    arrangements without rebuilding the widget tree.

    What actually changes: the root's flex direction, which axis the content
    fills, the order of the two children (the rail is left of the content, the
    bar below it), and then the nav container's own variant. The nav part is
    `nav_rail.apply_variant`, which swaps container styles, flex placement and
    the destination widths; its indicator re-places itself from the layout pass.
    """

    widgets = await get_widgets([config])
    variant = config[CONF_VARIANT]
    tokens = get_tokens()
    destinations = get_state().nav_destinations
    async with LambdaContext(args, where=action_id) as context:
        for widget in widgets:
            root = str(widget.obj)
            nav = f"{root}_navigation"
            content = f"{root}_content"
            layout = ROOT_ROW if variant == RAIL else ROOT_COLUMN
            rows = [
                f"lv_obj_set_flex_flow({root}, {layout[CONF_FLEX_FLOW]});",
                f"lv_obj_set_style_flex_main_place({root}, {layout[CONF_FLEX_ALIGN_MAIN]}, LV_STATE_DEFAULT);",
                f"lv_obj_set_style_flex_cross_place({root}, {layout[CONF_FLEX_ALIGN_CROSS]}, LV_STATE_DEFAULT);",
                f"lv_obj_set_style_flex_track_place({root}, {layout[CONF_FLEX_ALIGN_TRACK]}, LV_STATE_DEFAULT);",
            ]
            # Size the content along the *main* axis of the new direction with 0
            # and let flex_grow take the rest: LV_SIZE_CONTENT would size it to
            # its own (scrolling) children instead, pushing the bar off screen.
            if variant == RAIL:
                # Content fills the remaining width in a row; the rail goes first
                # so it lands on the left edge.
                rows += [
                    f"lv_obj_set_width({content}, 0);",
                    f"lv_obj_set_height({content}, lv_pct(100));",
                    f"lv_obj_move_to_index({nav}, 0);",
                ]
            else:
                rows += [
                    f"lv_obj_set_width({content}, lv_pct(100));",
                    f"lv_obj_set_height({content}, 0);",
                    f"lv_obj_move_to_index({nav}, lv_obj_get_child_count({root}) - 1);",
                ]
            rows += await apply_variant(nav, variant, destinations.get(nav, []), tokens)
            rows.append(f"lv_obj_update_layout({root});")
            for row in rows:
                lv_add(RawStatement(row))
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())
