r"""`md3_nav_rail` — a Material 3 navigation rail or navigation bar.

One YAML widget expands to the container plus one destination per entry, each
built from a button, a 32dp indicator pill and a label. Selection is handled
inside the component, so no YAML glue is needed:

    - md3_nav_rail:
        id: nav
        variant: rail            # rail | bar
        destinations:
          - {id: nav_home, label: "Home", icon: "\mdi:home", active: true}
          - {id: nav_set,  label: "Settings", icon: "\mdi:cog", on_click: [...]}

M3 metrics used here:

* rail: 80dp wide, 56x56 destination, 56x32 indicator, 12dp insets
* bar:  80dp high, 64x56 destination, 64x32 indicator, 12dp top/bottom insets
* icon 24dp, label medium 12sp, 4dp between indicator and label

The destination button covers the whole 56x56 (rail) / 64x56 (bar) target, so
it meets the 48x48 minimum touch target. The indicator pill is created
non-clickable: plain `lv_obj` children are clickable by default and would
otherwise swallow presses in the upper half of the destination.

The destinations form one radio group: exactly one is checked, the one whose
page is showing, and the pill sits over it. A destination is checked on
`LV_EVENT_CLICKED`, the same event `lv_obj_send_event(..., LV_EVENT_CLICKED,
...)` produces from code. The destinations are deliberately *not* checkable:
LVGL's `checkable` toggles on release, so a gesture that ends without a click
(a finger that drifts off, a pan LVGL swallows) would check a destination
without switching the page, and the previous one would stay checked as well.
"""

import esphome.codegen as cg
from esphome.components.const import CONF_LABEL
import esphome.config_validation as cv
from esphome.const import CONF_ACTIVE, CONF_ICON, CONF_ID, CONF_VARIANT
from esphome.cpp_generator import RawStatement
from esphome.cpp_types import nullptr

from ..lvgl import widgets as lvgl_widgets
from ..lvgl.defines import (
    CONF_FLEX_ALIGN_CROSS,
    CONF_FLEX_ALIGN_MAIN,
    CONF_FLEX_ALIGN_TRACK,
    CONF_FLEX_FLOW,
    CONF_MAIN,
    CONF_PAD_ROW,
    CONF_STYLES,
    TYPE_FLEX,
    add_lv_use,
    literal,
)
from ..lvgl.lvcode import (
    EVENT_ARG,
    LambdaContext,
    lv,
    lv_add,
    lv_assign,
    lv_expr,
    lv_Pvariable,
)
from ..lvgl.schemas import container_schema
from ..lvgl.types import LV_STATE, lv_obj_t
from ..lvgl.widgets import Widget, WidgetType
from ..lvgl.widgets.button import button_spec
from ..lvgl.widgets.label import label_spec
from ..lvgl.widgets.obj import obj_spec
from . import (
    CONF_FONT_ICON,
    CONF_FONT_LABEL_MEDIUM,
    CONF_ON_SECONDARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_SECONDARY_CONTAINER,
    CONF_SURFACE,
    CONF_SURFACE_CONTAINER,
    get_state,
    get_tokens,
    motion,
)
from .colors import style_name
from .dpi import dp
from .helpers import (
    add_style,
    apply_layout,
    blend,
    disable_default_theme,
    drop_none,
    focus_enabled,
    focus_ring,
    make_child,
    strip_theme,
    style,
)
from .icons import ICON_SCHEMA

CONF_MD3_NAV_RAIL = "md3_nav_rail"
CONF_DESTINATIONS = "destinations"

RAIL = "rail"
BAR = "bar"

RAIL_WIDTH = 80
BAR_HEIGHT = 80
ITEM_HEIGHT = 56
RAIL_ITEM_WIDTH = 56
BAR_ITEM_WIDTH = 64
INDICATOR_HEIGHT = 32
INDICATOR_TOP = 2  # indicator is 2dp below the top of a 56dp item
LABEL_GAP = -2  # 4dp below the 32dp indicator (label bottom offset)
INSET = 12

# Layout options bypass the style validators, so they are pre-mapped here.
CONTAINER_LAYOUT = {
    RAIL: {
        "type": "flex",
        CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
        CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
        CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
        CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
        CONF_PAD_ROW: 8,
    },
    BAR: {
        "type": "flex",
        CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
        CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_SPACE_EVENLY",
        CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
        CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
    },
}

DESTINATION_SCHEMA = container_schema(
    button_spec,
    {
        cv.Required(CONF_LABEL): cv.string,
        cv.Optional(CONF_ICON): ICON_SCHEMA,
        cv.Optional(CONF_ACTIVE, default=False): cv.boolean,
    },
)

MD3_NAV_RAIL_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_VARIANT, default=RAIL): cv.one_of(RAIL, BAR, lower=True),
        cv.Required(CONF_DESTINATIONS): cv.ensure_list(DESTINATION_SCHEMA),
    }
)


def other_variant(variant: str) -> str:
    """The variant a nav container is *not* currently in."""

    return BAR if variant == RAIL else RAIL


async def ensure_variant_styles(tokens: dict) -> None:
    """Create the styles of *both* variants up front.

    The named-style cache gives every style name one object, so generating the
    unused variant here is what lets `apply_variant` swap container styles at
    run time: both objects exist in flash and differ only in what is applied.

    They are *materialised* here (`get_var()`), not left to the first caller: a
    style whose `get_var()` happens inside an action's lambda is emitted as
    `lv_style_init` plus its setters *in that lambda*, so every variant switch
    rebuilt the container style from the build-time tokens. In the light scheme
    that is invisible; in the dark one it is a rail that comes back light the
    first time the screen is repainted after a switch - which is what a rotation
    does.
    """

    for variant in (RAIL, BAR):
        await style(f"md3_nav_{variant}", _container_props(variant, tokens)).get_var()
        await style(f"md3_nav_item_{variant}", _item_props(tokens)).get_var()


async def apply_variant(
    nav: str, variant: str, destinations: list[str], tokens: dict
) -> list[str]:
    """C++ statements that move an existing nav container to ``variant``.

    ``nav`` is the container's C identifier, ``destinations`` the C identifiers
    of the destination buttons (their ``_pill`` children are derived). The
    indicator self-positions: the nav registers an ``LV_EVENT_LAYOUT_CHANGED``
    callback that re-places it over whichever destination is checked, so a
    layout pass at the end is all it needs.
    """

    current = await style(
        f"md3_nav_{variant}", _container_props(variant, tokens)
    ).get_var()
    stale = await style(
        f"md3_nav_{other_variant(variant)}",
        _container_props(other_variant(variant), tokens),
    ).get_var()
    layout = CONTAINER_LAYOUT[variant]
    # POC: the rail reuses the bar's item (icon above label), and a 56dp item
    # clips labels like "Climate". 64dp items need a 88dp rail to keep the 12dp
    # insets, so the rail is widened locally instead of changing the token.
    item_width = RAIL_ITEM_WIDTH if variant == RAIL else BAR_ITEM_WIDTH
    if variant == RAIL:
        item_width = BAR_ITEM_WIDTH
    statements = [
        f"lv_obj_remove_style({nav}, {stale}, LV_PART_MAIN);",
        f"lv_obj_add_style({nav}, {current}, LV_PART_MAIN);",
        f"lv_obj_set_flex_flow({nav}, {layout[CONF_FLEX_FLOW]});",
        f"lv_obj_set_style_flex_main_place({nav}, {layout[CONF_FLEX_ALIGN_MAIN]}, LV_STATE_DEFAULT);",
        f"lv_obj_set_style_flex_cross_place({nav}, {layout[CONF_FLEX_ALIGN_CROSS]}, LV_STATE_DEFAULT);",
        f"lv_obj_set_style_flex_track_place({nav}, {layout[CONF_FLEX_ALIGN_TRACK]}, LV_STATE_DEFAULT);",
        f"lv_obj_set_style_pad_row({nav}, {dp(layout.get(CONF_PAD_ROW, 0))}, LV_STATE_DEFAULT);",
        f"lv_obj_set_width({nav}_indicator, {dp(item_width)});",
    ]
    # The container's own size is set as a local property, not left to the
    # style: a local width from the previous variant survives the style swap
    # (local properties beat styles), which squeezed the bar into a 88dp box
    # when switching rail -> bar. Both variants set it explicitly.
    if variant == RAIL:
        statements.append(
            f"lv_obj_set_width({nav}, {dp(RAIL_WIDTH + item_width - RAIL_ITEM_WIDTH)});"
        )
        statements.append(f"lv_obj_set_height({nav}, lv_pct(100));")
    else:
        statements.append(f"lv_obj_set_width({nav}, lv_pct(100));")
        statements.append(f"lv_obj_set_height({nav}, {dp(BAR_HEIGHT)});")
    for dest in destinations:
        statements.append(f"lv_obj_set_width({dest}, {dp(item_width)});")
        statements.append(f"lv_obj_set_width({dest}_pill, {dp(item_width)});")
    statements.append(f"lv_obj_update_layout({nav});")
    return statements


def _container_props(variant: str, tokens: dict) -> dict:
    props = {
        "radius": 0,
        "border_width": 0,
        "shadow_width": 0,
        "pad_left": INSET,
        "pad_right": INSET,
        "pad_top": INSET,
        "pad_bottom": INSET,
    }
    if variant == RAIL:
        props.update(
            width=RAIL_WIDTH,
            height="lv_pct(100)",
            bg_color=tokens[CONF_SURFACE],
            bg_opa=1.0,
        )
    else:
        props.update(
            width="lv_pct(100)",
            height=BAR_HEIGHT,
            bg_color=tokens[CONF_SURFACE_CONTAINER],
            bg_opa=1.0,
            pad_left=0,
            pad_right=0,
        )
    return props


def _item_props(tokens: dict) -> dict:
    # LVGL's default theme would give the button a grey container and white
    # text; a destination is a bare touch target.
    return drop_none(
        {
            "height": ITEM_HEIGHT,
            "radius": ITEM_HEIGHT // 2,
            "bg_opa": 0.0,
            "border_width": 0,
            "shadow_width": 0,
            "pad_all": 0,
            "text_color": tokens[CONF_ON_SURFACE_VARIANT],
        }
    )


# M3 state layers sit on the indicator, not on the whole destination. LVGL
# keeps the state of the widget that was pressed, so the indicator states are
# proxied by an event callback below (see PROXY_STATE_LAYER). Only the pressed
# state is proxied: a touch panel sends a hover-over as the finger lands but
# never the hover-leave for the object it left, so a hover layer would stay on
# every destination the finger has ever visited - five grey pills after five
# taps. Pressed is cleared by LVGL on release and on press-lost.
STATE_LAYER = {"pressed": 0.10}

# LVGL cannot stack a translucent fill on top of the active container, so the
# checked state layers are blended in Python.
PROXY_STATE_LAYER = """
auto *pill = static_cast<lv_obj_t *>(lv_event_get_user_data(event));
switch (lv_event_get_code(event)) {
  case LV_EVENT_PRESSED: lv_obj_add_state(pill, LV_STATE_PRESSED); break;
  case LV_EVENT_RELEASED:
  case LV_EVENT_PRESS_LOST: lv_obj_remove_state(pill, LV_STATE_PRESSED); break;
  case LV_EVENT_FOCUSED: lv_obj_add_state(pill, LV_STATE_FOCUSED); break;
  case LV_EVENT_DEFOCUSED: lv_obj_remove_state(pill, LV_STATE_FOCUSED); break;
  default: break;
}
"""


class Md3NavRailType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_NAV_RAIL,
            lv_obj_t,
            (CONF_MAIN,),
            MD3_NAV_RAIL_SCHEMA,
            lv_name="obj",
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

        item_width = RAIL_ITEM_WIDTH if variant == RAIL else BAR_ITEM_WIDTH

        container = style(f"md3_nav_{variant}", _container_props(variant, tokens))
        add_style(var, await container.get_var())
        apply_layout(var, dict(CONTAINER_LAYOUT[variant]))

        active_index = next(
            (
                index
                for index, destination in enumerate(config[CONF_DESTINATIONS])
                if destination[CONF_ACTIVE]
            ),
            None,
        )
        indicator = await make_child(
            var,
            f"{config[CONF_ID].id}_indicator",
            obj_spec,
            {
                "width": item_width,
                "height": INDICATOR_HEIGHT,
                "radius": INDICATOR_HEIGHT // 2,
                "align": "TOP_LEFT",
                "x": 0,
                "y": 0,
                "bg_color": tokens[CONF_SECONDARY_CONTAINER],
                "bg_opa": 1.0,
                "border_width": 0,
                "shadow_width": 0,
                "pad_all": 0,
                "clickable": False,
                "scrollable": False,
                "floating": True,
                "ignore_layout": True,
            },
        )

        item_style = await style(
            f"md3_nav_item_{variant}", _item_props(tokens)
        ).get_var()

        on_surface = tokens[CONF_ON_SURFACE]
        layer_styles = []
        for state, alpha in STATE_LAYER.items():
            layer = await style(
                f"md3_nav_layer_{state}",
                {"bg_color": on_surface, "bg_opa": alpha},
            ).get_var()
            cg.add(motion.add_state_transition(layer))
            layer_styles.append((f"LV_STATE_{state.upper()}", layer))
            checked_layer = await style(
                f"md3_nav_layer_{state}_checked",
                {
                    "bg_color": blend(
                        tokens[CONF_SECONDARY_CONTAINER], on_surface, alpha
                    ),
                    "bg_opa": 1.0,
                },
            ).get_var()
            cg.add(motion.add_state_transition(checked_layer))
            layer_styles.append(
                (f"LV_STATE_{state.upper()} | LV_STATE_CHECKED", checked_layer)
            )

        get_state().nav_destinations[config[CONF_ID].id] = [
            str(dest[CONF_ID].id) for dest in config[CONF_DESTINATIONS]
        ]
        # Both variants' container/item styles have to exist in flash, otherwise
        # there is nothing for a runtime variant switch to apply.
        await ensure_variant_styles(tokens)

        destinations = []
        for dest in config[CONF_DESTINATIONS]:
            btn_props = {
                CONF_ID: dest[CONF_ID],
                CONF_STYLES: [item_style, *(dest.get(CONF_STYLES) or ())],
                "width": item_width,
                "radius": ITEM_HEIGHT // 2,
                # Not `checkable`: LVGL would toggle the destination on release,
                # so a gesture that ends without a click (finger drift, a gesture
                # LVGL swallows) would check it without switching the page and
                # leave the previous destination checked too. The selection below
                # is the only writer of this state.
                "state": {"checked": dest[CONF_ACTIVE]},
                # A state style from LVGL's default theme would otherwise
                # paint the checked destination with the theme's secondary
                # colour; only the label colour is wanted here (the pill
                # carries the container). The colour is a shared style rather
                # than a per-widget one so `md3_scheme` can rewrite it when the
                # colour scheme changes.
                "checked": {"bg_opa": 0.0},
            }
            btn_conf = {**dest, **btn_props}
            btn = lv_Pvariable(lv_obj_t, dest[CONF_ID])
            lv_assign(btn, lv_expr.button_create(var))
            add_style(
                btn,
                await style(
                    f"md3_nav_item_checked_text_{style_name(tokens[CONF_ON_SURFACE])}",
                    {"text_color": tokens[CONF_ON_SURFACE]},
                ).get_var(),
                "LV_PART_MAIN | LV_STATE_CHECKED",
            )
            # Register with the widget map so `on_click:` and the other widget
            # automations are wired by the standard LVGL trigger pass.
            widget = Widget.create(dest[CONF_ID].id, btn, button_spec, btn_conf)
            await lvgl_widgets.set_obj_properties(widget, btn_conf)

            pill = await make_child(
                btn,
                f"{dest[CONF_ID].id}_pill",
                obj_spec,
                drop_none(
                    {
                        "width": item_width,
                        "height": INDICATOR_HEIGHT,
                        "radius": INDICATOR_HEIGHT // 2,
                        "align": "TOP_MID",
                        "y": INDICATOR_TOP,
                        "bg_opa": 0.0,
                        "border_width": 0,
                        "shadow_width": 0,
                        "pad_all": 0,
                        "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                        # keep the whole destination clickable
                        "clickable": False,
                        "scrollable": False,
                        "state": {"checked": dest[CONF_ACTIVE]},
                        # the shared indicator paints the active pill; the
                        # per-item pill only carries icon/text colour and state
                        "checked": {"bg_opa": 0.0},
                    }
                ),
            )

            add_style(
                pill,
                await style(
                    f"md3_nav_pill_checked_text_{style_name(tokens[CONF_ON_SECONDARY_CONTAINER])}",
                    {"text_color": tokens[CONF_ON_SECONDARY_CONTAINER]},
                ).get_var(),
                "LV_PART_MAIN | LV_STATE_CHECKED",
            )
            for selector, layer_style in layer_styles:
                add_style(pill, layer_style, selector)

            if focus_enabled(tokens):
                focus = focus_ring(tokens[CONF_ON_SURFACE])
                for state in ("FOCUSED", "FOCUS_KEY"):
                    add_style(
                        pill,
                        await style("md3_nav_focus", focus).get_var(),
                        f"LV_STATE_{state}",
                    )

            async with LambdaContext(EVENT_ARG, where=dest[CONF_ID]) as state_layer:
                state_layer.add(RawStatement(PROXY_STATE_LAYER))
            lv.obj_add_event_cb(
                btn,
                await state_layer.get_lambda(),
                literal("LV_EVENT_ALL"),
                pill,
            )

            if icon := dest.get(CONF_ICON):
                await make_child(
                    pill,
                    f"{dest[CONF_ID].id}_icon",
                    label_spec,
                    drop_none(
                        {
                            "text": icon,
                            "align": "CENTER",
                            "text_font": tokens.get(CONF_FONT_ICON),
                        }
                    ),
                )

            await make_child(
                btn,
                f"{dest[CONF_ID].id}_label",
                label_spec,
                drop_none(
                    {
                        "text": dest[CONF_LABEL],
                        "align": "BOTTOM_MID",
                        "y": LABEL_GAP,
                        "text_align": "CENTER",
                        "text_font": tokens.get(CONF_FONT_LABEL_MEDIUM),
                    }
                ),
            )

            destinations.append((btn, pill))

        # One radio group: the destination that was clicked is the checked one
        # and the others are cleared from there. Nothing else writes this state
        # (the destinations are not checkable), so the check follows the page
        # the click switched to. `VALUE_CHANGED` runs the same selection for
        # anything that toggles a destination from code.
        for index, (btn, pill) in enumerate(destinations):
            async with LambdaContext(
                EVENT_ARG, where=config[CONF_DESTINATIONS][index][CONF_ID]
            ) as action:
                lv.obj_add_state(btn, LV_STATE.CHECKED)
                lv.obj_add_state(pill, LV_STATE.CHECKED)
                for other, (other_btn, other_pill) in enumerate(destinations):
                    if other == index:
                        continue
                    lv.obj_remove_state(other_btn, LV_STATE.CHECKED)
                    lv.obj_remove_state(other_pill, LV_STATE.CHECKED)
                lv_add(
                    RawStatement(
                        f"material_design3::motion::nav_indicator_to({indicator}, {btn}, {motion.NAV_DURATION}, {motion.curve(motion.EMPHASIZED_DECELERATE)});"
                    )
                )
            callback = await action.get_lambda()
            for event in ("CLICKED", "VALUE_CHANGED"):
                lv.obj_add_event_cb(
                    btn, callback, literal(f"LV_EVENT_{event}"), nullptr
                )

        active_button = (
            destinations[active_index][0] if active_index is not None else None
        )
        # The indicator is a floating child positioned from a destination's
        # coordinates, so it has to be re-placed whenever the bar lays out.
        # Read the *currently* checked destination at that moment: a layout
        # pass can happen after the user changed tabs (the page content under
        # the bar changed size), and snapping back to the destination that was
        # active at creation would leave the pill on the wrong item.
        cg.add(
            RawStatement(
                f"""lv_obj_add_event_cb({var}, [](lv_event_t * e) {{
  auto *nav = static_cast<lv_obj_t *>(lv_event_get_current_target(e));
  auto *indicator = lv_obj_get_child(nav, 0);
  lv_obj_t *button = nullptr;
  for (uint32_t i = 1; i < lv_obj_get_child_count(nav); i++) {{
    auto *child = lv_obj_get_child(nav, i);
    if (lv_obj_has_state(child, LV_STATE_CHECKED)) {{
      button = child;
      break;
    }}
  }}
  if (button == nullptr) {{
    lv_obj_add_flag(indicator, LV_OBJ_FLAG_HIDDEN);
  }} else {{
    material_design3::motion::nav_indicator_to(indicator, button, 0, {motion.curve(motion.EMPHASIZED_DECELERATE)});
  }}
}}, LV_EVENT_LAYOUT_CHANGED, nullptr);"""
            )
        )
        cg.add(RawStatement(f"lv_obj_update_layout({var});"))
        if active_button is None:
            cg.add(RawStatement(f"lv_obj_add_flag({indicator}, LV_OBJ_FLAG_HIDDEN);"))
        else:
            cg.add(
                RawStatement(
                    f"material_design3::motion::nav_indicator_to({indicator}, {active_button}, 0, {motion.curve(motion.EMPHASIZED_DECELERATE)});"
                )
            )


md3_nav_rail_spec = Md3NavRailType()
