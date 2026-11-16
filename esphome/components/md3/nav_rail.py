r"""`md3_nav_rail` — a Material 3 navigation rail or navigation bar.

One YAML widget expands to the container plus one destination per entry, each
built from a button, a 32dp indicator pill and a label. Selection is handled
inside the component, so no YAML glue is needed:

    - md3_nav_rail:
        id: nav
        variant: rail            # rail | bar
        destinations:
          - {id: nav_home, label: "Home", icon: "\\U000F02DC", active: true}
          - {id: nav_set,  label: "Settings", icon: "\\U000F0493", on_click: [...]}

M3 metrics used here:

* rail: 80dp wide, 56x56 destination, 56x32 indicator, 12dp insets
* bar:  80dp high, 64x56 destination, 64x32 indicator, 12dp top/bottom insets
* icon 24dp, label medium 12sp, 4dp between indicator and label

The destination button covers the whole 56x56 (rail) / 64x56 (bar) target, so
it meets the 48x48 minimum touch target. The indicator pill is created
non-clickable: plain `lv_obj` children are clickable by default and would
otherwise swallow presses in the upper half of the destination.
"""

import esphome.codegen as cg
from esphome.components.const import CONF_LABEL
import esphome.config_validation as cv
from esphome.const import CONF_ACTIVE, CONF_ICON, CONF_ID, CONF_VARIANT
from esphome.cpp_types import nullptr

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
from ..lvgl.lvcode import EVENT_ARG, LambdaContext, lv, lv_assign, lv_expr, lv_Pvariable
from ..lvgl.schemas import container_schema
from ..lvgl.types import LV_STATE, lv_obj_t
from ..lvgl.widgets import Widget, WidgetType, set_obj_properties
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
    get_tokens,
)
from .helpers import add_style, apply_layout, blend, drop_none, make_child, style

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
        cv.Optional(CONF_ICON): cv.string,
        cv.Optional(CONF_ACTIVE, default=False): cv.boolean,
    },
)

MD3_NAV_RAIL_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_VARIANT, default=RAIL): cv.one_of(RAIL, BAR, lower=True),
        cv.Required(CONF_DESTINATIONS): cv.ensure_list(DESTINATION_SCHEMA),
    }
)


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
# proxied by an event callback below (see PROXY_STATE_LAYER).
STATE_LAYER = {"hovered": 0.08, "pressed": 0.10}

# LVGL cannot stack a translucent fill on top of the active container, so the
# checked state layers are blended in Python.
PROXY_STATE_LAYER = """
auto *pill = static_cast<lv_obj_t *>(lv_event_get_user_data(event));
switch (lv_event_get_code(event)) {
  case LV_EVENT_PRESSED: lv_obj_add_state(pill, LV_STATE_PRESSED); break;
  case LV_EVENT_RELEASED:
  case LV_EVENT_PRESS_LOST: lv_obj_remove_state(pill, LV_STATE_PRESSED); break;
  case LV_EVENT_HOVER_OVER: lv_obj_add_state(pill, LV_STATE_HOVERED); break;
  case LV_EVENT_HOVER_LEAVE: lv_obj_remove_state(pill, LV_STATE_HOVERED); break;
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
        add_lv_use("button", "label", TYPE_FLEX)
        item_width = RAIL_ITEM_WIDTH if variant == RAIL else BAR_ITEM_WIDTH

        container = style(f"md3_nav_{variant}", _container_props(variant, tokens))
        add_style(var, await container.get_var())
        apply_layout(var, dict(CONTAINER_LAYOUT[variant]))

        item_style = await style(
            f"md3_nav_item_{variant}", _item_props(tokens)
        ).get_var()

        on_surface = tokens[CONF_ON_SURFACE]
        layer_styles = []
        for state, alpha in STATE_LAYER.items():
            layer_styles.append(
                (
                    f"LV_STATE_{state.upper()}",
                    await style(
                        f"md3_nav_layer_{state}",
                        {"bg_color": on_surface, "bg_opa": alpha},
                    ).get_var(),
                )
            )
            layer_styles.append(
                (
                    f"LV_STATE_{state.upper()} | LV_STATE_CHECKED",
                    await style(
                        f"md3_nav_layer_{state}_checked",
                        {
                            "bg_color": blend(
                                tokens[CONF_SECONDARY_CONTAINER], on_surface, alpha
                            ),
                            "bg_opa": 1.0,
                        },
                    ).get_var(),
                )
            )

        destinations = []
        for dest in config[CONF_DESTINATIONS]:
            btn_props = {
                CONF_ID: dest[CONF_ID],
                CONF_STYLES: [item_style, *(dest.get(CONF_STYLES) or ())],
                "width": item_width,
                "radius": ITEM_HEIGHT // 2,
                "checkable": True,
                "state": {"checked": dest[CONF_ACTIVE]},
                # A state style from LVGL's default theme would otherwise
                # paint the checked destination with the theme's secondary
                # colour; only the label colour is wanted here (the pill
                # carries the container).
                "checked": {"bg_opa": 0.0, "text_color": tokens[CONF_ON_SURFACE]},
            }
            btn_conf = {**dest, **btn_props}
            btn = lv_Pvariable(lv_obj_t, dest[CONF_ID])
            lv_assign(btn, lv_expr.button_create(var))
            # Register with the widget map so `on_click:` and the other widget
            # automations are wired by the standard LVGL trigger pass.
            widget = Widget.create(dest[CONF_ID].id, btn, button_spec, btn_conf)
            await set_obj_properties(widget, btn_conf)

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
                        "checked": {
                            "bg_color": tokens[CONF_SECONDARY_CONTAINER],
                            "bg_opa": 1.0,
                            "text_color": tokens[CONF_ON_SECONDARY_CONTAINER],
                        },
                    }
                ),
            )

            for selector, layer_style in layer_styles:
                add_style(pill, layer_style, selector)

            async with LambdaContext(EVENT_ARG, where=dest[CONF_ID]) as state_layer:
                state_layer.add(cg.RawStatement(PROXY_STATE_LAYER))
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

        # One radio destination: clicking a destination clears the others.
        for index, (btn, pill) in enumerate(destinations):
            async with LambdaContext(
                EVENT_ARG, where=config[CONF_DESTINATIONS][index][CONF_ID]
            ) as action:
                for other, (other_btn, other_pill) in enumerate(destinations):
                    if other == index:
                        continue
                    lv.obj_remove_state(other_btn, LV_STATE.CHECKED)
                    lv.obj_remove_state(other_pill, LV_STATE.CHECKED)
                lv.obj_add_state(btn, LV_STATE.CHECKED)
                lv.obj_add_state(pill, LV_STATE.CHECKED)
            lv.obj_add_event_cb(
                btn, await action.get_lambda(), literal("LV_EVENT_CLICKED"), nullptr
            )


md3_nav_rail_spec = Md3NavRailType()
