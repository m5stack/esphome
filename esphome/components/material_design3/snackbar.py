r"""`md3_snackbar` — a Material 3 snackbar.

    - md3_snackbar:
        id: toast
        message: "Scene saved to Living room"
        action:
          text: "Undo"
          on_click:
            - lvgl.obj.update: {id: toast, hidden: true}
        close: true
        visible: false

The M3 snackbar is a bottom overlay: inverse-surface container, 4dp corners,
elevation 3, body-medium inverse-on-surface text, a label-large inverse-primary
action and an optional 24dp close icon. One line is 48dp, two lines 68dp.

`visible: false` starts it hidden; show it with the normal object update:

    lvgl.obj.update:
      id: toast
      hidden: false

Only one snackbar should be visible at a time; that is a screen-composition
rule, not something this widget can enforce. `close:` dismisses the snackbar
itself; an action does not auto-dismiss it, matching the M3 guidance that
actionable snackbars persist until the user acts. Auto-dismiss is left to the
screen automation (a `delay` followed by a hide update), so showing a hidden
snackbar later does not race a timer that started at boot.
"""

from esphome import automation
from esphome.automation import StatelessLambdaAction
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ACTION, CONF_ID, CONF_MESSAGE, CONF_TEXT, CONF_VISIBLE
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import CONF_MAIN, TYPE_FLEX, add_lv_use
from ..lvgl.lvcode import LambdaContext, lv_add
from ..lvgl.schemas import container_schema
from ..lvgl.types import lv_obj_t
from ..lvgl.widgets import WidgetType, get_widgets
from ..lvgl.widgets.button import button_spec
from ..lvgl.widgets.label import label_spec
from ..lvgl.widgets.obj import obj_spec
from . import (
    CONF_FONT_ICON,
    CONF_FONT_ICON_18,
    CONF_INVERSE_ON_SURFACE,
    CONF_INVERSE_PRIMARY,
    CONF_INVERSE_SURFACE,
    get_tokens,
    motion,
)
from .dpi import dp
from .elevation import elevation_props
from .helpers import (
    add_style,
    apply_layout,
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
from .icons import ICONS
from .typography import font

CONF_MD3_SNACKBAR = "md3_snackbar"
CONF_CLOSE = "close"

HEIGHT = 48
TWO_LINE_HEIGHT = 68
CORNER_RADIUS = 4
SIDE_PAD = 16
SIDE_PAD_TRAILING = 8
LABEL_PAD = 14
ACTION_HEIGHT = 48
ACTION_PAD = 8
CLOSE_SIZE = 48
CLOSE_ICON = ICONS["mdi:close"]

ROW = {
    "type": "flex",
    "flex_flow": "LV_FLEX_FLOW_ROW",
    "flex_align_main": "LV_FLEX_ALIGN_START",
    "flex_align_cross": "LV_FLEX_ALIGN_CENTER",
    "flex_align_track": "LV_FLEX_ALIGN_CENTER",
    "pad_column": 8,
}

ACTION_SCHEMA = container_schema(button_spec, {cv.Required(CONF_TEXT): cv.string})

MD3_SNACKBAR_SCHEMA = cv.Schema(
    {
        cv.Required(CONF_MESSAGE): cv.string,
        cv.Optional(CONF_ACTION): ACTION_SCHEMA,
        cv.Optional(CONF_CLOSE, default=False): cv.boolean,
        cv.Optional(CONF_VISIBLE, default=True): cv.boolean,
    }
)


class Md3SnackbarType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_SNACKBAR,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_SNACKBAR_SCHEMA,
            lv_name="obj",
            # the text, action and close button are built once; visibility and
            # the other common properties still update normally
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("obj", "label", "button")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        motion.ensure_motion()
        has_trailing = CONF_ACTION in config or config[CONF_CLOSE]
        add_lv_use("label", "button", TYPE_FLEX)
        strip_theme(var)
        disable_default_theme(var)

        config.setdefault("align", "BOTTOM_MID")
        config.setdefault("y", -24)
        config.setdefault("clickable", False)
        config.setdefault("scrollable", False)
        add_style(
            var,
            await style(
                "md3_snackbar",
                {
                    "width": "lv_pct(100)",
                    "height": "LV_SIZE_CONTENT",
                    "min_width": 344,
                    "max_width": 672,
                    "min_height": HEIGHT,
                    "radius": CORNER_RADIUS,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_top": 0,
                    "pad_bottom": 0,
                    "pad_left": SIDE_PAD,
                    "pad_right": SIDE_PAD_TRAILING if has_trailing else SIDE_PAD,
                    "bg_color": tokens[CONF_INVERSE_SURFACE],
                    "bg_opa": 1.0,
                    "text_color": tokens[CONF_INVERSE_ON_SURFACE],
                    "text_font": font(tokens, "body_medium"),
                    **elevation_props(tokens, 3),
                },
            ).get_var(),
        )
        apply_layout(var, dict(ROW))

        message = await make_child(
            var,
            f"{config[CONF_ID].id}_message",
            label_spec,
            drop_none(
                {
                    "text": config[CONF_MESSAGE],
                    "text_color": tokens[CONF_INVERSE_ON_SURFACE],
                    "text_font": font(tokens, "body_medium"),
                    # body-medium line height 20 + 2 * 14 = 48 for one line,
                    # 68 for two lines, exactly the M3 container heights.
                    "pad_top": LABEL_PAD,
                    "pad_bottom": LABEL_PAD,
                    "pad_left": 0,
                    "pad_right": 0,
                }
            ),
        )
        grow(message, 1)

        if action := config.get(CONF_ACTION):
            action_button = await make_widget(
                var,
                f"{config[CONF_ID].id}_action",
                button_spec,
                action,
                strip=True,
            )
            add_style(
                action_button.obj,
                await style(
                    "md3_snackbar_action",
                    {
                        "height": ACTION_HEIGHT,
                        "radius": ACTION_HEIGHT // 2,
                        "border_width": 0,
                        "shadow_width": 0,
                        "pad_left": ACTION_PAD,
                        "pad_right": ACTION_PAD,
                        "pad_top": 0,
                        "pad_bottom": 0,
                        "bg_opa": 0.0,
                        "text_color": tokens[CONF_INVERSE_PRIMARY],
                        "text_font": font(tokens, "label_large"),
                    },
                ).get_var(),
            )
            for state, alpha in (("hovered", 0.08), ("pressed", 0.10)):
                add_style(
                    action_button.obj,
                    await style(
                        f"md3_snackbar_action_{state}",
                        {
                            "bg_color": tokens[CONF_INVERSE_PRIMARY],
                            "bg_opa": alpha,
                        },
                    ).get_var(),
                    f"LV_STATE_{state.upper()}",
                )
            if focus_enabled(tokens):
                ring = focus_ring(tokens[CONF_INVERSE_PRIMARY])
                for state in ("FOCUSED", "FOCUS_KEY"):
                    add_style(
                        action_button.obj,
                        await style("md3_snackbar_action_focus", ring).get_var(),
                        f"LV_STATE_{state}",
                    )
            apply_layout(action_button.obj, dict(ROW))

        if config[CONF_CLOSE]:
            close = await make_widget(
                var,
                f"{config[CONF_ID].id}_close",
                button_spec,
                {},
                strip=True,
            )
            add_style(
                close.obj,
                await style(
                    "md3_snackbar_close",
                    {
                        "width": CLOSE_SIZE,
                        "height": CLOSE_SIZE,
                        "radius": CLOSE_SIZE // 2,
                        "border_width": 0,
                        "shadow_width": 0,
                        "pad_all": 0,
                        "bg_opa": 0.0,
                        "text_color": tokens[CONF_INVERSE_ON_SURFACE],
                        "text_font": tokens.get(CONF_FONT_ICON)
                        or tokens.get(CONF_FONT_ICON_18),
                    },
                ).get_var(),
            )
            for state, alpha in (("hovered", 0.08), ("pressed", 0.10)):
                add_style(
                    close.obj,
                    await style(
                        f"md3_snackbar_close_{state}",
                        {
                            "bg_color": tokens[CONF_INVERSE_ON_SURFACE],
                            "bg_opa": alpha,
                        },
                    ).get_var(),
                    f"LV_STATE_{state.upper()}",
                )
            apply_layout(close.obj, dict(ROW))
            await make_child(
                close.obj,
                f"{config[CONF_ID].id}_close_icon",
                label_spec,
                {"text": CLOSE_ICON, "text_align": "CENTER"},
            )
            cg.add(
                RawStatement(
                    f"""lv_obj_add_event_cb({close.obj}, [](lv_event_t * e) {{
  material_design3::motion::snackbar_hide(static_cast<lv_obj_t *>(lv_event_get_user_data(e)), {motion.dp(motion.SNACKBAR_OFFSET)}, {motion.SNACKBAR_OUT_DURATION}, {motion.curve(motion.EMPHASIZED_ACCELERATE)});
}}, LV_EVENT_CLICKED, {var});"""
                )
            )

    async def to_code(self, w, config: dict) -> None:
        # Update actions run to_code on ESPHome 2026.10 and only carry the
        # hidden flag; the initial visibility belongs to the creation config.
        if CONF_VISIBLE not in config:
            return
        final_y = config.get("y", dp(-24))
        if not isinstance(final_y, int):
            final_y = dp(-24)
        cg.add(
            RawStatement(
                f"lv_obj_set_user_data({w.obj}, "
                f"reinterpret_cast<void *>(static_cast<intptr_t>({final_y + 1})));"
            )
        )
        if config[CONF_VISIBLE]:
            cg.add(motion.snackbar_show(f"{w.obj}"))
        else:
            cg.add(RawStatement(f"lv_obj_add_flag({w.obj}, LV_OBJ_FLAG_HIDDEN);"))


md3_snackbar_spec = Md3SnackbarType()


SNACKBAR_ACTION_SCHEMA = cv.maybe_simple_value(
    {cv.Required(CONF_ID): cv.use_id(lv_obj_t)},
    key=CONF_ID,
)


@automation.register_action(
    "lvgl.md3_snackbar.show",
    StatelessLambdaAction,
    SNACKBAR_ACTION_SCHEMA,
    synchronous=True,
)
async def snackbar_show_to_code(config, action_id, template_arg, args):
    widgets = await get_widgets([config])
    async with LambdaContext(args, where=action_id) as context:
        for widget in widgets:
            lv_add(motion.snackbar_show(f"{widget.obj}"))
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())


@automation.register_action(
    "lvgl.md3_snackbar.hide",
    StatelessLambdaAction,
    SNACKBAR_ACTION_SCHEMA,
    synchronous=True,
)
async def snackbar_hide_to_code(config, action_id, template_arg, args):
    widgets = await get_widgets([config])
    async with LambdaContext(args, where=action_id) as context:
        for widget in widgets:
            lv_add(motion.snackbar_hide(f"{widget.obj}"))
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())
