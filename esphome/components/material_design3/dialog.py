"""`md3_dialog` — a Material 3 basic dialog.

    - md3_dialog:
        id: confirm_delete
        headline: "Delete scene?"
        supporting: "This cannot be undone."
        actions:
          - {text: "Cancel", variant: text, on_click: [...]}
          - {text: "Delete", variant: filled, on_click: [...]}

Place it as a top-level widget: it covers the whole screen so that its scrim
blocks input to everything underneath. It starts hidden (`visible: false`), so
the usual way to open one is a widget update on the thing that triggers it:

    on_click:
      - lvgl.obj.update:
          id: confirm_delete
          hidden: false

M3 metrics: 28dp corner radius, surface-container-high container, 24dp padding,
24dp between the text and the action row, 320dp wide (M3 allows 280-560). The
scrim is 32 % black, the M3 modal scrim value.
"""

from esphome import automation
from esphome.automation import StatelessLambdaAction
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ACTIONS, CONF_ID, CONF_TEXT, CONF_VISIBLE
from esphome.cpp_generator import RawStatement

from ..const import CONF_SUPPORTING
from ..lvgl.defines import (
    CONF_FLEX_ALIGN_CROSS,
    CONF_FLEX_ALIGN_MAIN,
    CONF_FLEX_ALIGN_TRACK,
    CONF_FLEX_FLOW,
    CONF_LAYOUT,
    CONF_MAIN,
    CONF_PAD_COLUMN,
    CONF_PAD_ROW,
    TYPE_FLEX,
    add_lv_use,
)
from ..lvgl.lvcode import LambdaContext, lv_add
from ..lvgl.schemas import container_schema
from ..lvgl.types import lv_obj_t
from ..lvgl.widgets import WidgetType, get_widgets
from ..lvgl.widgets.label import label_spec
from ..lvgl.widgets.obj import obj_spec
from . import (
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_SURFACE_CONTAINER_HIGH,
    get_tokens,
    motion,
)
from .button import md3_button_spec
from .elevation import elevation_props
from .helpers import (
    add_style,
    apply_layout,
    disable_default_theme,
    drop_none,
    make_child,
    make_widget,
    strip_theme,
    style,
)
from .typography import font

CONF_MD3_DIALOG = "md3_dialog"
CONF_HEADLINE = "headline"

WIDTH = 320
RADIUS = 28
PAD = 24
ACTION_GAP = 8

COLUMN = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_COLUMN",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_START",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_START",
    CONF_PAD_ROW: 16,
}
ACTIONS = {
    "type": "flex",
    CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
    CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_END",
    CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
    CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
    CONF_PAD_COLUMN: ACTION_GAP,
}

ACTION_SCHEMA = container_schema(md3_button_spec, {cv.Required(CONF_TEXT): cv.string})

MD3_DIALOG_SCHEMA = cv.Schema(
    {
        cv.Required(CONF_HEADLINE): cv.string,
        cv.Optional(CONF_SUPPORTING): cv.string,
        cv.Optional(CONF_ACTIONS): cv.ensure_list(ACTION_SCHEMA),
        cv.Optional(CONF_VISIBLE, default=False): cv.boolean,
    }
)


class Md3DialogType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_DIALOG,
            obj_spec.w_type,
            (CONF_MAIN,),
            MD3_DIALOG_SCHEMA,
            lv_name="obj",
            # the tree is built once; updates only change common properties
            modify_schema={},
        )

    def get_uses(self) -> tuple:
        return ("obj", "label", "button")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        widget_id = config[CONF_ID].id
        motion.ensure_motion()
        add_lv_use("label", "button", TYPE_FLEX)

        strip_theme(var)
        disable_default_theme(var)
        add_style(var, await style("md3_dialog_scrim", self._scrim_props()).get_var())
        apply_layout(
            var,
            {
                "type": "flex",
                CONF_FLEX_FLOW: "LV_FLEX_FLOW_ROW",
                CONF_FLEX_ALIGN_MAIN: "LV_FLEX_ALIGN_CENTER",
                CONF_FLEX_ALIGN_CROSS: "LV_FLEX_ALIGN_CENTER",
                CONF_FLEX_ALIGN_TRACK: "LV_FLEX_ALIGN_CENTER",
            },
        )

        card = await make_child(
            var,
            f"{widget_id}_card",
            obj_spec,
            self._card_props(tokens),
        )
        await make_child(
            card,
            f"{widget_id}_headline",
            label_spec,
            drop_none(
                {
                    "text": config[CONF_HEADLINE],
                    "text_color": tokens[CONF_ON_SURFACE],
                    "text_font": font(tokens, "headline_small")
                    or font(tokens, "title_large"),
                }
            ),
        )
        if supporting := config.get(CONF_SUPPORTING):
            await make_child(
                card,
                f"{widget_id}_supporting",
                label_spec,
                drop_none(
                    {
                        "text": supporting,
                        "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                        "text_font": font(tokens, "body_medium"),
                    }
                ),
            )
        if actions := config.get(CONF_ACTIONS):
            row = await make_child(
                card, f"{widget_id}_actions", obj_spec, self._actions_props()
            )
            for index, action in enumerate(actions):
                await make_widget(
                    row, f"{widget_id}_action_{index}", md3_button_spec, action
                )

    @staticmethod
    def _scrim_props() -> dict:
        return {
            "radius": 0,
            "border_width": 0,
            "width": "lv_pct(100)",
            "height": "lv_pct(100)",
            "pad_all": 0,
            "bg_color": 0x000000,
            "bg_opa": 0.32,
        }

    @staticmethod
    def _card_props(tokens: dict) -> dict:
        return {
            "width": WIDTH,
            "height": "LV_SIZE_CONTENT",
            "radius": RADIUS,
            "border_width": 0,
            "pad_all": PAD,
            "pad_row": 16,
            "bg_color": tokens[CONF_SURFACE_CONTAINER_HIGH],
            "bg_opa": 1.0,
            # M3 dialogs sit at elevation 3
            **elevation_props(tokens, 3),
            CONF_LAYOUT: dict(COLUMN),
        }

    @staticmethod
    def _actions_props() -> dict:
        return {
            "width": "lv_pct(100)",
            "height": "LV_SIZE_CONTENT",
            "radius": 0,
            "border_width": 0,
            "pad_all": 0,
            "bg_opa": 0.0,
            CONF_LAYOUT: dict(ACTIONS),
        }

    async def to_code(self, w, config: dict) -> None:
        # ESPHome 2026.10 runs to_code for update actions too; the scrim and
        # the initial visibility only exist on the creation config.
        if CONF_HEADLINE not in config:
            return
        if config[CONF_VISIBLE]:
            cg.add(motion.dialog_show(f"{w.obj}"))
        else:
            cg.add(RawStatement(f"lv_obj_move_foreground({w.obj});"))
            cg.add(RawStatement(f"lv_obj_add_flag({w.obj}, LV_OBJ_FLAG_HIDDEN);"))


md3_dialog_spec = Md3DialogType()


DIALOG_ACTION_SCHEMA = cv.maybe_simple_value(
    {cv.Required(CONF_ID): cv.use_id(lv_obj_t)},
    key=CONF_ID,
)


@automation.register_action(
    "lvgl.md3_dialog.show",
    StatelessLambdaAction,
    DIALOG_ACTION_SCHEMA,
    synchronous=True,
)
async def dialog_show_to_code(config, action_id, template_arg, args):
    widgets = await get_widgets([config])
    async with LambdaContext(args, where=action_id) as context:
        for widget in widgets:
            lv_add(motion.dialog_show(f"{widget.obj}"))
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())


@automation.register_action(
    "lvgl.md3_dialog.hide",
    StatelessLambdaAction,
    DIALOG_ACTION_SCHEMA,
    synchronous=True,
)
async def dialog_hide_to_code(config, action_id, template_arg, args):
    widgets = await get_widgets([config])
    async with LambdaContext(args, where=action_id) as context:
        for widget in widgets:
            lv_add(motion.dialog_hide(f"{widget.obj}"))
    return cg.new_Pvariable(action_id, template_arg, await context.get_lambda())
