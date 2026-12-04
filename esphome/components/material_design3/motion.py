"""Material 3 motion tokens and animation helpers.

LVGL's built-in switch, slider and bar animations only expose a duration (and
use a linear path). The M3 motion system is defined by duration + easing pairs,
so the components that need a faithful curve call the small inline helpers in
``motion.h`` instead:

* switch handle size and slider handle press width
* linear progress value changes
* snackbar entry/exit (slide + fade)

The curves are the M3 emphasized set:

* emphasized: 500ms, cubic-bezier(0.2, 0, 0, 1)
* emphasized decelerate: 400ms, cubic-bezier(0.05, 0.7, 0.1, 1)
* emphasized accelerate: 200ms, cubic-bezier(0.3, 0, 0.8, 0.15)

Components use short durations from those curves, e.g. switch 200ms, slider
press 200ms, progress 300ms, snackbar 400ms in / 200ms out.
"""

from esphome import codegen as cg
from esphome.cpp_generator import RawStatement

from . import get_state
from .dpi import dp

EMPHASIZED = "EMPHASIZED"
EMPHASIZED_DECELERATE = "EMPHASIZED_DECELERATE"
EMPHASIZED_ACCELERATE = "EMPHASIZED_ACCELERATE"

SWITCH_DURATION = 200
SLIDER_PRESS_DURATION = 200
PROGRESS_DURATION = 300
SNACKBAR_IN_DURATION = 400
SNACKBAR_OUT_DURATION = 200
SNACKBAR_OFFSET = 64
DIALOG_IN_DURATION = 400
DIALOG_OUT_DURATION = 200
OVERLAY_IN_DURATION = 400
OVERLAY_OUT_DURATION = 200
OVERLAY_OFFSET = 24
ARC_DURATION = 300
STATE_DURATION = 150
LABEL_DURATION = 180
MENU_IN_DURATION = 200
MENU_OUT_DURATION = 150
TAB_DURATION = 300
NAV_DURATION = 300


def ensure_motion() -> None:
    """Emit the motion helper include once per configuration run."""

    state = get_state()
    if state.motion_helpers_emitted:
        return
    state.motion_helpers_emitted = True
    cg.add_global(
        RawStatement('#include "esphome/components/material_design3/motion.h"')
    )


def curve(name: str) -> str:
    """Return a C++ motion curve enum value."""

    return f"material_design3::motion::Curve::{name}"


def snackbar_show(obj: str, offset: int = SNACKBAR_OFFSET) -> RawStatement:
    ensure_motion()
    return RawStatement(
        f"material_design3::motion::snackbar_show({obj}, {dp(offset)}, {SNACKBAR_IN_DURATION}, "
        f"{curve(EMPHASIZED_DECELERATE)});"
    )


def snackbar_hide(obj: str, offset: int = SNACKBAR_OFFSET) -> RawStatement:
    ensure_motion()
    return RawStatement(
        f"material_design3::motion::snackbar_hide({obj}, {dp(offset)}, {SNACKBAR_OUT_DURATION}, "
        f"{curve(EMPHASIZED_ACCELERATE)});"
    )


def overlay_show(
    obj: str, target_y: int = 0, offset: int = OVERLAY_OFFSET
) -> RawStatement:
    ensure_motion()
    return RawStatement(
        f"material_design3::motion::overlay_show({obj}, {dp(target_y)}, {dp(offset)}, "
        f"{OVERLAY_IN_DURATION}, {curve(EMPHASIZED_DECELERATE)});"
    )


def overlay_hide(
    obj: str, target_y: int = 0, offset: int = OVERLAY_OFFSET
) -> RawStatement:
    ensure_motion()
    return RawStatement(
        f"material_design3::motion::overlay_hide({obj}, {dp(target_y)}, {dp(offset)}, "
        f"{OVERLAY_OUT_DURATION}, {curve(EMPHASIZED_ACCELERATE)});"
    )


def dialog_show(obj: str) -> RawStatement:
    ensure_motion()
    return RawStatement(
        f"material_design3::motion::dialog_show({obj}, {DIALOG_IN_DURATION}, "
        f"{curve(EMPHASIZED_DECELERATE)});"
    )


def dialog_hide(obj: str) -> RawStatement:
    ensure_motion()
    return RawStatement(
        f"material_design3::motion::dialog_hide({obj}, {DIALOG_OUT_DURATION}, "
        f"{curve(EMPHASIZED_ACCELERATE)});"
    )


def add_state_transition(style_var) -> RawStatement:
    ensure_motion()
    return RawStatement(f"material_design3::motion::add_state_transition({style_var});")
