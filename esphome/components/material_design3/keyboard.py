"""`md3_keyboard` — a Material 3 on-screen keyboard.

    - md3_text_field:
        id: room_name
        label: "Room name"
    - md3_keyboard:
        textarea: room_name
        mode: text_lower

The keyboard is an LVGL keyboard nested in a thin `obj` wrapper. The wrapper
gives the screen one stable widget id and a fixed 240dp height; the inner
keyboard still goes through ESPHome's normal keyboard code, so `textarea:`,
`mode:` and the automatic textarea attachment work unchanged.

M3 skin: surface-container-low board, 4dp-radius surface-container-highest keys,
primary-container keys while pressed and a surface-container-high face for
active modifier keys. The key labels use LVGL's default face because the
modifier keys are LV_SYMBOL_* glyphs, which the UI label faces do not contain.
"""

from esphome import automation
from esphome.automation import StatelessLambdaAction
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_VISIBLE
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import CONF_MAIN, add_lv_use
from ..lvgl.lvcode import LambdaContext, lv_add
from ..lvgl.types import lv_obj_t
from ..lvgl.widgets import WidgetType, get_widgets
from ..lvgl.widgets.keyboard import keyboard_spec
from ..lvgl.widgets.obj import obj_spec
from . import (
    CONF_FONT_KEYBOARD,
    CONF_ON_PRIMARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_PRIMARY_CONTAINER,
    CONF_SURFACE_CONTAINER_HIGH,
    CONF_SURFACE_CONTAINER_HIGHEST,
    CONF_SURFACE_CONTAINER_LOW,
    get_tokens,
    motion,
)
from .helpers import add_style, disable_default_theme, make_widget, strip_theme, style

CONF_MD3_KEYBOARD = "md3_keyboard"

HEIGHT = 240
KEYBOARD_SLIDE = 48
KEYBOARD_DURATION = 300
KEY_RADIUS = 4
KEY_GAP = 4
BOARD_PAD = 6

MD3_KEYBOARD_SCHEMA = keyboard_spec.schema.extend(
    {cv.Optional(CONF_VISIBLE, default=True): cv.boolean}
)


class Md3KeyboardType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_KEYBOARD,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_KEYBOARD_SCHEMA,
            lv_name="obj",
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("obj",)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        motion.ensure_motion()
        add_lv_use(*keyboard_spec.get_uses())
        strip_theme(var)
        disable_default_theme(var)
        add_style(
            var,
            await style(
                "md3_keyboard",
                {
                    "width": "lv_pct(100)",
                    "height": HEIGHT,
                    "radius": 0,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_all": 0,
                    "bg_opa": 0.0,
                },
            ).get_var(),
        )

        keyboard = await make_widget(
            var,
            f"{config[CONF_ID].id}_keyboard",
            keyboard_spec,
            {
                **{key: value for key, value in config.items() if key != CONF_ID},
                "width": "lv_pct(100)",
                "height": "lv_pct(100)",
                "pad_all": 0,
            },
        )

        add_style(
            keyboard.obj,
            await style(
                "md3_keyboard_board",
                {
                    "radius": 0,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_all": BOARD_PAD,
                    "pad_row": KEY_GAP,
                    "pad_column": KEY_GAP,
                    "bg_color": tokens[CONF_SURFACE_CONTAINER_LOW],
                    "bg_opa": 1.0,
                },
            ).get_var(),
        )
        key_props = {
            "radius": KEY_RADIUS,
            "border_width": 0,
            "shadow_width": 0,
            "bg_color": tokens[CONF_SURFACE_CONTAINER_HIGHEST],
            "bg_opa": 1.0,
            "text_color": tokens[CONF_ON_SURFACE],
        }
        keyboard_font = tokens.get(CONF_FONT_KEYBOARD)
        if keyboard_font is not None:
            key_props["text_font"] = keyboard_font
        key_style = await style("md3_keyboard_key", key_props).get_var()
        cg.add(motion.add_state_transition(key_style))
        if keyboard_font is None:
            # The modifier/action keys use LV_SYMBOL_* glyphs. Without a merged
            # UI+symbol face the default LVGL face is the only safe choice.
            cg.add(
                RawStatement(f"lv_style_set_text_font({key_style}, LV_FONT_DEFAULT);")
            )
        add_style(keyboard.obj, key_style, "LV_PART_ITEMS")
        key_pressed = await style(
            "md3_keyboard_key_pressed",
            {
                "bg_color": tokens[CONF_PRIMARY_CONTAINER],
                "bg_opa": 1.0,
                "text_color": tokens[CONF_ON_PRIMARY_CONTAINER],
            },
        ).get_var()
        cg.add(motion.add_state_transition(key_pressed))
        add_style(keyboard.obj, key_pressed, "LV_PART_ITEMS | LV_STATE_PRESSED")
        key_checked = await style(
            "md3_keyboard_key_checked",
            {
                "bg_color": tokens[CONF_SURFACE_CONTAINER_HIGH],
                "bg_opa": 1.0,
                "text_color": tokens[CONF_ON_SURFACE],
            },
        ).get_var()
        cg.add(motion.add_state_transition(key_checked))
        add_style(keyboard.obj, key_checked, "LV_PART_ITEMS | LV_STATE_CHECKED")

    async def to_code(self, w, config: dict) -> None:
        if CONF_VISIBLE not in config:
            return
        if not config[CONF_VISIBLE]:
            cg.add(RawStatement(f"lv_obj_add_flag({w.obj}, LV_OBJ_FLAG_HIDDEN);"))


md3_keyboard_spec = Md3KeyboardType()

KEYBOARD_ACTION_SCHEMA = cv.maybe_simple_value(
    {cv.Required(CONF_ID): cv.use_id(lv_obj_t)},
    key=CONF_ID,
)


@automation.register_action(
    "lvgl.md3_keyboard.show",
    StatelessLambdaAction,
    KEYBOARD_ACTION_SCHEMA,
    synchronous=True,
)
async def keyboard_show_to_code(config, action_id, template_arg, args):
    widgets = await get_widgets([config])
    async with LambdaContext(args, where=action_id) as context:
        for widget in widgets:
            lv_add(
                RawStatement(
                    f"material_design3::motion::overlay_show({widget.obj}, 0, {motion.dp(KEYBOARD_SLIDE)}, "
                    f"{KEYBOARD_DURATION}, {motion.curve(motion.EMPHASIZED_DECELERATE)});"
                )
            )
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())


@automation.register_action(
    "lvgl.md3_keyboard.hide",
    StatelessLambdaAction,
    KEYBOARD_ACTION_SCHEMA,
    synchronous=True,
)
async def keyboard_hide_to_code(config, action_id, template_arg, args):
    widgets = await get_widgets([config])
    async with LambdaContext(args, where=action_id) as context:
        for widget in widgets:
            lv_add(
                RawStatement(
                    f"material_design3::motion::overlay_hide({widget.obj}, 0, {motion.dp(KEYBOARD_SLIDE)}, "
                    f"{motion.OVERLAY_OUT_DURATION}, {motion.curve(motion.EMPHASIZED_ACCELERATE)});"
                )
            )
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())
