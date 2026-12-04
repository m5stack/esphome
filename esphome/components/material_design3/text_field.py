"""`md3_text_field` — a Material 3 text field.

    - md3_text_field:
        id: room_name
        label: "Room name"
        placeholder: "e.g. Living room"
        variant: outlined        # outlined | filled
        one_line: true
        max_length: 40
        on_value: [...]

The widget *is* an LVGL textarea, so `text`, `placeholder_text`, `one_line`,
`password_mode`, `max_length`, `accepted_chars`, `on_value` and `on_ready` all
work exactly as they do for `textarea:`. On top of that it gets the M3 field
chrome: a 56dp container, 4dp radius, the floating label and the outlined/filled
colours. `error: true` switches the outline and the label to the error role.

The floating label is always in the floated position (as on `md3_select`):
following focus and typed text would need a per-event label animation and a
second copy of the label inside the field. For a form that is a deliberate
simplification, not an unfinished state.
"""

import esphome.codegen as cg
from esphome.components.const import CONF_LABEL
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_TEXT, CONF_VARIANT
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import CONF_ONE_LINE, add_lv_use, literal
from ..lvgl.lv_validation import lv_bool
from ..lvgl.lvcode import lv
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.label import label_spec
from ..lvgl.widgets.textarea import TEXTAREA_SCHEMA, textarea_spec
from . import (
    CONF_ERROR,
    CONF_ON_PRIMARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_PRIMARY,
    CONF_PRIMARY_CONTAINER,
    get_tokens,
    motion,
)
from .fields import (
    OUTLINED,
    VARIANTS,
    add_ext_draw,
    error_label_props,
    error_props,
    field_props,
    label_props,
    resting_label_props,
)
from .helpers import (
    add_style,
    disable_default_theme,
    drop_none,
    make_child,
    strip_theme,
    style,
)
from .typography import font

CONF_MD3_TEXT_FIELD = "md3_text_field"

_TEXTAREA_KEYS = {
    key: value for key, value in TEXTAREA_SCHEMA.items() if key.schema != CONF_ONE_LINE
}

MD3_TEXT_FIELD_SCHEMA = cv.Schema(
    {
        **_TEXTAREA_KEYS,
        cv.Optional(CONF_LABEL): cv.string,
        cv.Optional(CONF_VARIANT, default=OUTLINED): cv.one_of(*VARIANTS, lower=True),
        cv.Optional(CONF_ERROR, default=False): cv.boolean,
        cv.Optional(CONF_ONE_LINE, default=True): lv_bool,
    }
)


class Md3TextFieldType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_TEXT_FIELD,
            textarea_spec.w_type,
            textarea_spec.parts,
            MD3_TEXT_FIELD_SCHEMA,
            lv_name="textarea",
            modify_schema=textarea_spec.modify_schema,
        )

    def get_uses(self) -> tuple:
        return ("textarea", "label")

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        add_lv_use("textarea", "label")
        variant = config[CONF_VARIANT]
        is_error = config[CONF_ERROR]
        strip_theme(var)
        disable_default_theme(var)
        field_style = await style(
            f"md3_text_field_{variant}",
            field_props(variant, tokens, font_role="body_large"),
        ).get_var()
        add_style(var, field_style)
        cg.add(motion.add_state_transition(field_style))
        add_style(
            var,
            await style(
                "md3_text_field_placeholder",
                {
                    "text_color": tokens[CONF_ON_SURFACE_VARIANT],
                    "text_font": font(tokens, "body_large"),
                    # the resting label occupies the value position until
                    # focus, so the placeholder only appears while focused
                    "text_opa": 0.0,
                },
            ).get_var(),
            "LV_PART_TEXTAREA_PLACEHOLDER",
        )
        add_style(
            var,
            await style(
                "md3_text_field_placeholder_focus",
                {"text_opa": 1.0},
            ).get_var(),
            "LV_PART_TEXTAREA_PLACEHOLDER | LV_STATE_FOCUSED",
        )
        add_style(
            var,
            await style(
                "md3_text_field_cursor",
                {"bg_color": tokens[CONF_PRIMARY], "bg_opa": 1.0},
            ).get_var(),
            "LV_PART_CURSOR",
        )
        add_style(
            var,
            await style(
                "md3_text_field_selected",
                {
                    "bg_color": tokens[CONF_PRIMARY_CONTAINER],
                    "bg_opa": 1.0,
                    "text_color": tokens[CONF_ON_PRIMARY_CONTAINER],
                },
            ).get_var(),
            "LV_PART_SELECTED",
        )

        # M3 focus: the outline becomes 2dp primary. A filled field draws the
        # 2dp line along the bottom edge instead.
        if variant == OUTLINED:
            focus = {"border_width": 2, "border_color": tokens[CONF_PRIMARY]}
        else:
            focus = {
                "border_side": "bottom",
                "border_width": 2,
                "border_color": tokens[CONF_PRIMARY],
            }
        if is_error:
            error_style = await style(
                f"md3_text_field_{variant}_error", error_props(variant, tokens)
            ).get_var()
            cg.add(motion.add_state_transition(error_style))
            add_style(var, error_style)
            focus = dict(focus, border_color=tokens[CONF_ERROR])
        focus_style = await style(f"md3_text_field_{variant}_focus", focus).get_var()
        cg.add(motion.add_state_transition(focus_style))
        add_style(var, focus_style, "LV_STATE_FOCUSED")
        disabled = {"text_opa": 0.38}
        if variant == OUTLINED:
            disabled.update(
                bg_opa=0.0,
                border_color=tokens[CONF_ON_SURFACE],
                border_opa=0.12,
            )
        else:
            disabled.update(
                bg_color=tokens[CONF_ON_SURFACE],
                bg_opa=0.04,
            )
        add_style(
            var,
            await style(f"md3_text_field_{variant}_disabled", disabled).get_var(),
            "LV_STATE_DISABLED",
        )

        if label := config.get(CONF_LABEL):
            motion.ensure_motion()
            lv.obj_add_flag(var, literal("LV_OBJ_FLAG_OVERFLOW_VISIBLE"))
            add_ext_draw(var)
            widget_id = config[CONF_ID].id
            error_extra = error_label_props(tokens) if is_error else {}
            resting = await make_child(
                var,
                f"{widget_id}_label_resting",
                label_spec,
                drop_none(resting_label_props(label, tokens) | error_extra),
            )
            floating = await make_child(
                var,
                f"{widget_id}_label",
                label_spec,
                drop_none(label_props(variant, label, tokens) | error_extra),
            )
            labels_name = f"md3_tf_labels_{widget_id}"
            cg.add(
                RawStatement(
                    f"static material_design3::motion::TextFieldLabels {labels_name} = "
                    f"{{ {resting}, {floating} }};"
                )
            )
            initial_active = bool(config.get(CONF_TEXT))
            cg.add(
                RawStatement(
                    f"lv_obj_set_style_opa({resting}, "
                    f"{'LV_OPA_TRANSP' if initial_active else 'LV_OPA_COVER'}, 0);"
                )
            )
            cg.add(
                RawStatement(
                    f"lv_obj_set_style_opa({floating}, "
                    f"{'LV_OPA_COVER' if initial_active else 'LV_OPA_TRANSP'}, 0);"
                )
            )
            for event in ("FOCUSED", "DEFOCUSED", "VALUE_CHANGED", "STATE_CHANGED"):
                cg.add(
                    RawStatement(
                        f"""lv_obj_add_event_cb({var}, [](lv_event_t * e) {{
  material_design3::motion::text_field_label_update(static_cast<lv_obj_t *>(lv_event_get_current_target(e)), static_cast<material_design3::motion::TextFieldLabels *>(lv_event_get_user_data(e)), {motion.LABEL_DURATION}, {motion.curve(motion.EMPHASIZED_DECELERATE)});
}}, LV_EVENT_{event}, &{labels_name});"""
                    )
                )

    async def to_code(self, w, config: dict) -> None:
        await textarea_spec.to_code(w, config)


md3_text_field_spec = Md3TextFieldType()
