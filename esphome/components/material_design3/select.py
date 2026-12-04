"""`md3_select` — a Material 3 select (exposed dropdown).

    - md3_select:
        id: environment
        label: "Environment"
        options: [Home, Office, Lab]
        selected_index: 0
        on_value: [...]

The widget *is* an LVGL dropdown, so `options`, `selected_index`,
`selected_text`, `symbol`, `dir`, `dropdown_list` and `on_value` all work
exactly as they do for `dropdown:`. On top of that it gets the M3 field chrome:

* outlined (default): 1dp outline, 4dp radius, the label notches the outline
* filled: surface-container-highest, 4dp radius, the label sits inside the field
* the value is set in the `body_large` face, like an `md3_text_field`
* the arrow is the `font_icon` face (M3 uses a 24dp chevron) on `on_surface_variant`
* the popup list is styled as an M3 menu, since the LVGL default theme is off:
  `body_large` items with menu leading on them, a 4dp radius container and the
  selected item on `secondary_container`
"""

from esphome import automation
from esphome.automation import StatelessLambdaAction
import esphome.codegen as cg
from esphome.components.const import CONF_LABEL
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_OPTIONS, CONF_VARIANT
from esphome.cpp_generator import RawStatement

from ..lvgl import widgets as lvgl_widgets
from ..lvgl.defines import (
    CONF_DIR,
    CONF_INDICATOR,
    CONF_MAIN,
    CONF_SELECTED_INDEX,
    CONF_SELECTED_TEXT,
    CONF_SYMBOL,
    literal,
)
from ..lvgl.lv_validation import lv_int, lv_text
from ..lvgl.lvcode import LambdaContext, LocalVariable, lv, lv_add, lv_expr
from ..lvgl.types import lv_obj_t
from ..lvgl.widgets import Widget, WidgetType, get_widgets
from ..lvgl.widgets.dropdown import (
    DROPDOWN_SCHEMA,
    DROPDOWN_UPDATE_SCHEMA,
    dropdown_list_spec,
    dropdown_spec,
)
from ..lvgl.widgets.label import label_spec
from . import (
    CONF_FONT_ICON,
    CONF_ON_SECONDARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_SECONDARY_CONTAINER,
    CONF_SHADOW,
    CONF_SURFACE_CONTAINER,
    get_tokens,
    motion,
)
from .fields import OUTLINED, RADIUS, VARIANTS, add_ext_draw, field_props, label_props
from .helpers import (
    add_style,
    disable_default_theme,
    drop_none,
    focus_enabled,
    focus_ring,
    make_child,
    strip_theme,
    style,
)
from .typography import font

CONF_MD3_SELECT = "md3_select"
CONF_DROPDOWN_LIST = "dropdown_list"

CHEVRON_DOWN = "\U000f0140"
ARROW_PADDING = 16

# The popup is an M3 menu, so its items use the menu type scale (`body_large`,
# 16sp) rather than the field's face.
MENU_FONT_ROLE = "body_large"
# M3 lays a menu item out on a 48dp row: a 24dp line box plus 24dp of leading.
# LVGL draws the options as one label and sizes each row from the font line
# height plus the text line space, so this is what makes the rows breathe and
# what gives the selected row its pill height. The box grows half the leading
# above and below the line, so the text stays optically centred in the pill.
MENU_LINE_SPACE = 12
# Menu container padding: 8dp above and below keeps the leading of the first and
# last row inside the container, and the side inset lines the option text up
# with the field's value text.
MENU_PAD_Y = 8
MENU_PAD_X = 16


def _menu_font(tokens: dict):
    """Return the face the menu items are set in."""

    return font(tokens, MENU_FONT_ROLE, "body_medium")


MD3_SELECT_SCHEMA = DROPDOWN_SCHEMA.extend(
    {
        cv.Optional(CONF_LABEL): cv.string,
        cv.Optional(CONF_VARIANT, default=OUTLINED): cv.one_of(*VARIANTS, lower=True),
    }
)


def _field_props(variant: str, tokens: dict) -> dict:
    return field_props(
        variant,
        tokens,
        font_role="body_large",
        pad_right=ARROW_PADDING + 24,
    )


def _arrow_props(tokens: dict) -> dict:
    return drop_none(
        {
            "pad_right": ARROW_PADDING,
            "text_color": tokens[CONF_ON_SURFACE_VARIANT],
            "text_font": tokens.get(CONF_FONT_ICON),
        }
    )


def _list_props(tokens: dict) -> dict:
    # M3 menu: surface-container, 4dp radius, elevation 2
    return drop_none(
        {
            "bg_color": tokens[CONF_SURFACE_CONTAINER],
            "bg_opa": 1.0,
            "radius": RADIUS,
            "border_width": 0,
            "pad_top": MENU_PAD_Y,
            "pad_bottom": MENU_PAD_Y,
            "pad_left": MENU_PAD_X,
            "pad_right": MENU_PAD_X,
            "text_color": tokens[CONF_ON_SURFACE],
            "text_font": _menu_font(tokens),
            "text_line_space": MENU_LINE_SPACE,
            "drop_shadow_color": tokens[CONF_SHADOW],
            "drop_shadow_opa": 0.15,
            "drop_shadow_radius": 6,
            "drop_shadow_offset_x": 0,
            "drop_shadow_offset_y": 2,
        }
    )


def _option_props(tokens: dict, hovered: bool = False, selected: bool = False) -> dict:
    # The row box is not a child object: LVGL paints it behind the option text
    # using the *selected part's* font and line space, so those two have to
    # match the list's exactly or the pill lands off the text. Horizontal inset
    # comes from the list padding, so there is none here.
    props = {
        "radius": RADIUS,
        "bg_opa": 0.0,
        "text_color": tokens[CONF_ON_SURFACE],
        "text_font": _menu_font(tokens),
        "text_line_space": MENU_LINE_SPACE,
    }
    if selected:
        props.update(
            bg_color=tokens[CONF_SECONDARY_CONTAINER],
            bg_opa=1.0,
            text_color=tokens[CONF_ON_SECONDARY_CONTAINER],
        )
    elif hovered:
        props.update(bg_color=tokens[CONF_ON_SURFACE], bg_opa=0.08)
    return props


class Md3SelectType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_SELECT,
            dropdown_spec.w_type,
            (CONF_MAIN, CONF_INDICATOR),
            MD3_SELECT_SCHEMA,
            lv_name="dropdown",
            modify_schema=DROPDOWN_UPDATE_SCHEMA,
        )

    def get_uses(self) -> tuple:
        return ("dropdown", "label")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        variant = config[CONF_VARIANT]
        motion.ensure_motion()
        strip_theme(var)
        disable_default_theme(var)
        # The floating label sits on the outline, i.e. partly outside the field.
        lv.obj_add_flag(var, literal("LV_OBJ_FLAG_OVERFLOW_VISIBLE"))
        add_ext_draw(var)

        field_style = await style(
            f"md3_select_{variant}", _field_props(variant, tokens)
        ).get_var()
        add_style(var, field_style)
        cg.add(motion.add_state_transition(field_style))
        add_style(
            var,
            await style("md3_select_arrow", _arrow_props(tokens)).get_var(),
            "LV_PART_INDICATOR",
        )
        with LocalVariable(
            "md3_select_list", lv_obj_t, lv_expr.dropdown_get_list(var)
        ) as list_obj:
            add_style(
                list_obj, await style("md3_select_popup", _list_props(tokens)).get_var()
            )
            # The list draws all options as one label and highlights two rows
            # through LV_PART_SELECTED: the pressed row (its only "hover", since
            # the rows are not separate objects) and the selected row.
            for name, props, selector in (
                (
                    "md3_select_option_hover",
                    _option_props(tokens, hovered=True),
                    "LV_PART_SELECTED | LV_STATE_PRESSED",
                ),
                (
                    "md3_select_option_selected",
                    _option_props(tokens, selected=True),
                    "LV_PART_SELECTED | LV_STATE_CHECKED",
                ),
            ):
                option_style = await style(name, props).get_var()
                cg.add(motion.add_state_transition(option_style))
                add_style(list_obj, option_style, selector)
            cg.add(
                RawStatement(
                    f"""lv_obj_add_event_cb({var}, [](lv_event_t * e) {{
  auto *list = static_cast<lv_obj_t *>(lv_event_get_user_data(e));
  lv_event_code_t code = lv_event_get_code(e);
  if (code == LV_EVENT_READY) {{
    lv_obj_set_user_data(list, reinterpret_cast<void *>(1));
    material_design3::motion::menu_show(list, {motion.MENU_IN_DURATION}, {motion.curve(motion.EMPHASIZED_DECELERATE)});
  }} else if (code == LV_EVENT_CANCEL) {{
    if (lv_obj_get_user_data(list) != nullptr) {{
      lv_obj_set_user_data(list, nullptr);
      lv_obj_remove_flag(list, LV_OBJ_FLAG_HIDDEN);
      material_design3::motion::menu_hide(list, {motion.MENU_OUT_DURATION}, {motion.curve(motion.EMPHASIZED_ACCELERATE)});
    }}
  }}
}}, LV_EVENT_ALL, {list_obj});"""
                )
            )

        if focus_enabled(tokens):
            focus = focus_ring(tokens[CONF_ON_SURFACE])
            for state in ("FOCUSED", "FOCUS_KEY"):
                focus_style = await style("md3_select_focus", focus).get_var()
                cg.add(motion.add_state_transition(focus_style))
                add_style(var, focus_style, f"LV_STATE_{state}")

        if label := config.get(CONF_LABEL):
            await make_child(
                var,
                f"{config[CONF_ID].id}_label",
                label_spec,
                label_props(variant, label, tokens),
            )

    async def to_code(self, w: Widget, config: dict) -> None:
        if options := config.get(CONF_OPTIONS):
            lv_add(w.var.set_options(options))
        if symbol := config.get(CONF_SYMBOL) or CHEVRON_DOWN:
            lv.dropdown_set_symbol(w.obj, cg.safe_exp(symbol))
        if (selected := config.get(CONF_SELECTED_INDEX)) is not None:
            value = await lv_int.process(selected)
            lv_add(w.var.set_selected_index(value, literal("LV_ANIM_OFF")))
        if (selected := config.get(CONF_SELECTED_TEXT)) is not None:
            value = await lv_text.process(selected)
            lv_add(w.var.set_selected_text(value, literal("LV_ANIM_OFF")))
        if dirn := config.get(CONF_DIR):
            lv.dropdown_set_dir(w.obj, literal(dirn))
        if dlist := config.get(CONF_DROPDOWN_LIST):
            with LocalVariable(
                "md3_select_user_list", lv_obj_t, lv_expr.dropdown_get_list(w.obj)
            ) as list_obj:
                dwid = Widget(list_obj, dropdown_list_spec, dlist)
                await lvgl_widgets.set_obj_properties(dwid, dlist)


md3_select_spec = Md3SelectType()


SELECT_ACTION_SCHEMA = cv.maybe_simple_value(
    {cv.Required(CONF_ID): cv.use_id(lv_obj_t)},
    key=CONF_ID,
)


@automation.register_action(
    "lvgl.md3_select.open",
    StatelessLambdaAction,
    SELECT_ACTION_SCHEMA,
    synchronous=True,
)
async def select_open_to_code(config, action_id, template_arg, args):
    widgets = await get_widgets([config])
    async with LambdaContext(args, where=action_id) as context:
        for widget in widgets:
            lv_add(lv.dropdown_open(widget.obj))
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())


@automation.register_action(
    "lvgl.md3_select.close",
    StatelessLambdaAction,
    SELECT_ACTION_SCHEMA,
    synchronous=True,
)
async def select_close_to_code(config, action_id, template_arg, args):
    widgets = await get_widgets([config])
    async with LambdaContext(args, where=action_id) as context:
        for widget in widgets:
            lv_add(lv.dropdown_close(widget.obj))
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())
