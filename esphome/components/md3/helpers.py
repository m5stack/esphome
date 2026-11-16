"""Shared plumbing for the `md3_*` widgets.

Everything here is deliberately thin: the widgets build *declarative* config
dictionaries (the same keys a hand-written YAML widget would use) and hand them
to the LVGL component's own code generation, so an `md3_*` widget behaves
exactly like the equivalent YAML.

Two LVGL details drive the design:

* Named styles cannot carry state selectors, so the M3 state layers are added
  as styles *with* a state selector (``LV_STATE_PRESSED`` …).
* Styles added later win, so a component style is inserted first and the user's
  own ``styles:`` stay additive and keep the last word.
"""

from esphome import codegen as cg
from esphome.const import CONF_TYPE
from esphome.core import ID
from esphome.cpp_generator import MockObj

from ..lvgl.defines import (
    CONF_FLEX_ALIGN_CROSS,
    CONF_FLEX_ALIGN_MAIN,
    CONF_FLEX_ALIGN_TRACK,
    CONF_FLEX_FLOW,
    CONF_PAD_COLUMN,
    CONF_PAD_ROW,
    literal,
)
from ..lvgl.lvcode import lv
from ..lvgl.styles import LVStyle
from ..lvgl.types import lv_obj_t
from ..lvgl.widgets import Widget, WidgetType, set_obj_properties

# LVStyle instances are global; keep one per name so the generated style is
# emitted once no matter how many widgets use it.
_STYLES: dict[str, LVStyle] = {}


def style(name: str, props: dict) -> LVStyle:
    """Return (and cache) the named style built from ``props``."""

    if name not in _STYLES:
        _STYLES[name] = LVStyle(name, props)
    return _STYLES[name]


def blend(base: int, over: int, alpha: float) -> int:
    """Composite ``over`` at ``alpha`` onto ``base`` (both 0xRRGGBB).

    LVGL cannot stack two fills inside one object, so M3 state layers drawn on
    a coloured container have to be pre-blended here.
    """

    return sum(
        int(
            round(
                ((base >> shift) & 0xFF) * (1 - alpha)
                + ((over >> shift) & 0xFF) * alpha
            )
        )
        << shift
        for shift in (16, 8, 0)
    )


def drop_none(props: dict) -> dict:
    """Strip unset entries so an optional token can simply be omitted."""

    return {key: value for key, value in props.items() if value is not None}


def add_style(obj: MockObj, style_var: MockObj, state: str = "LV_PART_MAIN") -> None:
    """Attach ``style_var`` to ``obj`` for ``state`` (default: the main part).

    Styles added here come *before* the user's own styles, which the LVGL
    component applies after ``on_create`` — so per-instance styles still win.
    """

    lv.obj_add_style(obj, style_var, literal(state))


def apply_layout(obj: MockObj, layout: dict) -> None:
    """Apply a flex layout dict to ``obj``.

    Layout options are not style properties, so they are emitted as direct
    calls; a user-supplied ``layout:`` is applied later by the framework and
    therefore takes precedence.

    ``layout`` values must already be LVGL constants (``LV_FLEX_FLOW_ROW`` …).
    """

    lv.obj_set_layout(obj, literal(f"LV_LAYOUT_{layout[CONF_TYPE].upper()}"))
    if flow := layout.get(CONF_FLEX_FLOW):
        lv.obj_set_flex_flow(obj, literal(flow))
    for prop, key in (
        ("flex_main_place", CONF_FLEX_ALIGN_MAIN),
        ("flex_cross_place", CONF_FLEX_ALIGN_CROSS),
        ("flex_track_place", CONF_FLEX_ALIGN_TRACK),
        ("pad_row", CONF_PAD_ROW),
        ("pad_column", CONF_PAD_COLUMN),
    ):
        if (value := layout.get(key)) is not None:
            if isinstance(value, str):
                value = literal(value)
            lv.call(f"obj_set_style_{prop}", obj, value, literal("LV_STATE_DEFAULT"))


async def make_child(
    parent: MockObj, name: str, spec: WidgetType, props: dict
) -> MockObj:
    """Create one of a widget's own children from a declarative config dict.

    ``props`` uses the normal YAML style keys (``text``, ``align``,
    ``width`` …), so the standard validators run and the child ends up
    identical to a hand-written widget.
    """

    var = cg.Pvariable(ID(name, type=lv_obj_t), await spec.obj_creator(parent, props))
    widget = Widget(var, spec, props)
    await spec.on_create(var, props)
    await set_obj_properties(widget, props)
    await spec.to_code(widget, props)
    return var
