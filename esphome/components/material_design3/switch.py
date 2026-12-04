"""`md3_switch` — a Material 3 switch.

    - md3_switch:
        id: wifi_switch
        state: {checked: true}
        on_value: [...]

M3 metrics (`medium`, the spec size): a 52x32 track with a 16dp handle when off
and a 24dp handle when on. `small` (36x22 track, 12dp/16dp handle) is provided
for dense layouts.

Colours: the track is surface-container-highest with a 2dp outline when off and
primary when on; the handle is outline when off and on-primary when on.

LVGL derives the knob size from the padding of ``LV_PART_KNOB``: the knob area
starts as the whole widget box and is shrunk by those paddings, so a *negative*
padding is what makes the knob smaller than the track. ``radius`` is set to the
track radius, which LVGL clamps to half the knob, so the handle stays round at
both sizes.

The handle is a fixed size per state: animating the padding would only have five
whole-dp steps between 16 and 24 (the padding is an integer) and reads as a jump
rather than a transition.
"""

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_COLOR, CONF_SIZE, CONF_STATE
from esphome.core import TimePeriodMilliseconds
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import CONF_INDICATOR, CONF_KNOB, CONF_MAIN
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.switch import switch_spec
from . import (
    CONF_ON_PRIMARY,
    CONF_ON_SURFACE,
    CONF_OUTLINE,
    CONF_SURFACE_CONTAINER_HIGHEST,
    get_tokens,
    motion,
)
from .colors import COLOR_SCHEMA, resolve, style_name
from .helpers import (
    add_style,
    blend,
    clear_touch_hover,
    disable_default_theme,
    focus_enabled,
    focus_ring,
    strip_theme,
    style,
)

CONF_MD3_SWITCH = "md3_switch"

SMALL = "small"
MEDIUM = "medium"

# size -> (track width, track height, handle off, handle on)
METRICS = {
    SMALL: (36, 22, 12, 16),
    MEDIUM: (52, 32, 16, 24),
}

MD3_SWITCH_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_SIZE, default=MEDIUM): cv.one_of(SMALL, MEDIUM, lower=True),
        # Checked track colour; defaults to the theme primary so an entity
        # switch (a light that is on) can keep its own state colour.
        cv.Optional(CONF_COLOR, default="primary"): COLOR_SCHEMA,
    }
)


def _track_props(tokens: dict, size: str, checked: bool, on_colour: int) -> dict:
    width, height, _, _ = METRICS[size]
    props = {
        "width": width,
        "height": height,
        "radius": height // 2,
        "pad_all": 0,
        "border_width": 2,
        "border_color": tokens[CONF_OUTLINE],
        "bg_color": tokens[CONF_SURFACE_CONTAINER_HIGHEST],
        "bg_opa": 1.0,
        "anim_duration": TimePeriodMilliseconds(milliseconds=motion.SWITCH_DURATION),
    }
    if checked:
        props.update(bg_color=on_colour, border_width=0)
    return props


def _knob_props(
    tokens: dict, size: str, checked: bool, state: str | None = None
) -> dict:
    _, height, _, _ = METRICS[size]
    colour = tokens[CONF_ON_PRIMARY] if checked else tokens[CONF_OUTLINE]
    if state is not None:
        # M3 state layer over the handle, pre-composited: LVGL cannot stack fills
        alpha = 0.08 if state == "hovered" else 0.10
        colour = blend(colour, tokens[CONF_ON_SURFACE], alpha)
    return {
        "radius": height // 2,
        "bg_color": colour,
        "bg_opa": 1.0,
        "border_width": 0,
    }


class Md3SwitchType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_SWITCH,
            switch_spec.w_type,
            (CONF_MAIN, CONF_INDICATOR, CONF_KNOB),
            MD3_SWITCH_SCHEMA,
            lv_name="switch",
        )

    def get_uses(self) -> tuple:
        return ("switch",)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        size = config[CONF_SIZE]
        on_colour = resolve(tokens, config[CONF_COLOR])
        colour_suffix = style_name(config[CONF_COLOR])
        strip_theme(var)
        disable_default_theme(var)

        styles = [
            (
                f"md3_switch_{size}",
                _track_props(tokens, size, False, on_colour),
                "LV_PART_MAIN",
            ),
            (
                f"md3_switch_{size}_on_{colour_suffix}",
                _track_props(tokens, size, True, on_colour),
                "LV_STATE_CHECKED",
            ),
            (
                f"md3_switch_{size}_knob",
                _knob_props(tokens, size, False),
                "LV_PART_KNOB",
            ),
            (
                f"md3_switch_{size}_knob_on",
                _knob_props(tokens, size, True),
                "LV_PART_KNOB | LV_STATE_CHECKED",
            ),
        ]
        for state in ("hovered", "pressed"):
            styles += [
                (
                    f"md3_switch_{size}_knob_{state}",
                    _knob_props(tokens, size, False, state),
                    f"LV_PART_KNOB | LV_STATE_{state.upper()}",
                ),
                (
                    f"md3_switch_{size}_knob_{state}_on",
                    _knob_props(tokens, size, True, state),
                    f"LV_PART_KNOB | LV_STATE_{state.upper()} | LV_STATE_CHECKED",
                ),
            ]
        if focus_enabled(tokens):
            focus = focus_ring(tokens[CONF_ON_SURFACE])
            for state in ("FOCUSED", "FOCUS_KEY"):
                styles.append(
                    (
                        f"md3_switch_{size}_focus",
                        focus,
                        f"LV_STATE_{state}",
                    )
                )

        for name, props, selector in styles:
            add_style(var, await style(name, props).get_var(), selector)
        clear_touch_hover(var)

        # The knob size is driven by a local knob padding so it can be
        # animated on every toggle. Keeping it in the checked-state style
        # would make the size jump before the animation starts.
        motion.ensure_motion()
        _, height, knob_off, knob_on = METRICS[size]
        off_pad = -((height - knob_off) // 2)
        on_pad = -((height - knob_on) // 2)
        initial_checked = config.get(CONF_STATE, {}).get("checked", False)
        cg.add(
            RawStatement(
                f"lv_obj_set_style_pad_all({var}, {on_pad if initial_checked else off_pad}, "
                "LV_PART_KNOB);"
            )
        )
        cg.add(
            RawStatement(
                f"""lv_obj_add_event_cb({var}, [](lv_event_t * e) {{
  auto * obj = static_cast<lv_obj_t *>(lv_event_get_current_target(e));
  lv_state_t prev = lv_event_get_prev_state(e);
  if (((prev ^ lv_obj_get_state(obj)) & LV_STATE_CHECKED) == 0) return;
  int32_t pad = lv_obj_has_state(obj, LV_STATE_CHECKED) ? {on_pad} : {off_pad};
  material_design3::motion::animate_knob_pad(obj, pad, {motion.SWITCH_DURATION}, {motion.curve(motion.EMPHASIZED_DECELERATE)});
}}, LV_EVENT_STATE_CHANGED, nullptr);"""
            )
        )


md3_switch_spec = Md3SwitchType()
