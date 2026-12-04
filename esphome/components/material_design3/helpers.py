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
from esphome.const import CONF_ID, CONF_TYPE
from esphome.core import ID
from esphome.cpp_generator import MockObj, RawStatement

from ..lvgl import widgets as lvgl_widgets
from ..lvgl.defines import (
    CONF_FLEX_ALIGN_CROSS,
    CONF_FLEX_ALIGN_MAIN,
    CONF_FLEX_ALIGN_TRACK,
    CONF_FLEX_FLOW,
    CONF_PAD_COLUMN,
    CONF_PAD_ROW,
    literal,
)
from ..lvgl.lvcode import lv, lv_add
from ..lvgl.styles import LVStyle
from ..lvgl.types import lv_obj_t
from ..lvgl.widgets import Widget, WidgetType, add_widgets
from . import get_state
from .dpi import scale_layout, scale_props

# LVGL's default theme paints every widget before we get to it: white card
# containers, forced button label colours, a black tint on press and padding on
# objects that only exist to lay children out. Every `md3_*` widget therefore
# starts from a clean object.

# The theme belongs to the display, so it can only be replaced once the first
# md3 widget has been created - after that no widget in the config gets default
# chrome any more, including hand-written `lvgl:` widgets.
_THEME_FLAG = "md3_theme_disabled"
# one-element set used as a "already emitted" flag (avoids a `global`)


# style name -> the properties it was created with, kept so `md3_scheme` can
# rewrite the role colours in place when the colour scheme changes. It lives in
# CORE.data because a module-level dict would leak from one build to the next.
def scheme_styles() -> dict[str, dict]:
    """Return {style name: scaled properties} for every generated style."""

    from esphome.core import CORE

    return CORE.data.setdefault("material_design3_scheme_styles", {})


def style(name: str, props: dict) -> LVStyle:
    """Return the named style, using LVGL's own named-style cache.

    ``LVStyle.get_style`` keeps one style per name, so the generated style is
    emitted once no matter how many widgets use it. The first call owns the
    properties; later callers with the same name share them.
    """

    style_obj = LVStyle.get_style(name)
    if style_obj.style is None:
        scaled = scale_props(props)
        style_obj.style = scaled
        scheme_styles()[name] = scaled
    return style_obj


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


def strip_theme(obj: MockObj) -> None:
    """Drop the styles LVGL's default theme put on a freshly created object.

    Called before any `md3_*` style is added, so the widget is styled only by
    this component (and by the user's own `styles:`/state blocks).
    """

    lv.obj_remove_style_all(obj)


def disable_default_theme(obj: MockObj) -> None:
    """Install "no theme" on the display the first time an md3 widget is made."""

    state = get_state()
    if not state.theme_flag_emitted:
        state.theme_flag_emitted = True
        cg.add_global(RawStatement(f"static bool {_THEME_FLAG} = false;"))
    cg.add(
        RawStatement(
            f"""
  if (!{_THEME_FLAG}) {{
    {_THEME_FLAG} = true;
    lv_display_set_theme(lv_obj_get_display({obj}), nullptr);
  }}"""
        )
    )


def focus_enabled(tokens: dict) -> bool:
    """Whether the `material_design3: focus_ring:` option is on."""

    return bool(tokens.get("focus_ring"))


def focus_ring(colour: int, pad: int = -2, width: int = 2) -> dict:
    """M3 focus indicator: a ``width`` dp ring, ``pad`` dp away from the edge.

    ``pad`` defaults to -2, i.e. the ring is drawn *inside* the widget: an
    LVGL outline is painted outside the box, where any parent with a tight box
    (a flex row that hugs its children) clips it away.
    """

    return {
        "outline_width": width,
        "outline_pad": pad,
        "outline_color": colour,
        "outline_opa": 1.0,
    }


def grow(obj: MockObj, value: int = 1) -> None:
    """Let a flex item take the free space of its track."""

    lv.obj_set_style_flex_grow(obj, value, literal("LV_STATE_DEFAULT"))


def clear_touch_hover(obj: MockObj) -> None:
    """Drop LVGL's hover state when a touch ends on the object.

    A touch panel sends `HOVER_OVER` as the finger lands but never the matching
    `HOVER_LEAVE` - there is no pointer that leaves - so any widget that paints
    a hover layer keeps it: every card a finger has touched stays shaded, and a
    dashboard looks like all of its tiles are selected. The press layer is the
    touch feedback; this clears the hover one when the press ends, and a real
    pointer (a mouse on the host preview) still hovers as before.
    """

    cg.add(
        RawStatement(
            f"""lv_obj_add_event_cb({obj}, [](lv_event_t * e) {{
  lv_obj_remove_state(static_cast<lv_obj_t *>(lv_event_get_current_target(e)), LV_STATE_HOVERED);
}}, LV_EVENT_RELEASED, nullptr);"""
        )
    )


def add_style(obj: MockObj, style_var: MockObj, state: str = "LV_PART_MAIN") -> None:
    """Attach ``style_var`` to ``obj`` for ``state`` (default: the main part).

    Styles added here come *before* the user's own styles, which the LVGL
    component applies after ``on_create`` — so per-instance styles still win.
    """

    # Every md3 widget passes through here, so this is where the scheme
    # collects the roots it walks when a scheme change has to rewrite the
    # colours a widget sets itself.
    cg.add(RawStatement(f"material_design3::scheme::note_widget({obj});"))
    lv.obj_add_style(obj, style_var, literal(state))


def apply_layout(obj: MockObj, layout: dict) -> None:
    """Apply a flex layout dict to ``obj``.

    Layout options are not style properties, so they are emitted as direct
    calls; a user-supplied ``layout:`` is applied later by the framework and
    therefore takes precedence.

    ``layout`` values must already be LVGL constants (``LV_FLEX_FLOW_ROW`` …).
    """

    layout = scale_layout(layout)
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


async def make_widget(
    parent: MockObj,
    name: str,
    spec: WidgetType,
    config: dict,
    wid: ID | None = None,
    strip: bool = False,
) -> Widget:
    """Create a *registering* child widget of any `md3_*` type.

    Differs from :func:`make_child` in two ways: the widget is added to the
    widget map, so its `on_click:`/`on_value:` automations are wired by the
    standard LVGL trigger pass, and ``config`` is passed through as-is so the
    widget's own code generation sees its validated options.

    ``wid`` keeps an id the user gave a list item or an app bar action; a
    generated id is replaced by ``name`` so auto-created widgets get stable,
    readable names. Non-compound widgets are always declared as ``lv_obj_t``,
    because LVGL's create functions return the base type.
    """

    wid = wid or config.get(CONF_ID)
    if not isinstance(wid, ID) or not wid.is_manual:
        wid = ID(name, type=lv_obj_t)
    if spec.is_compound():
        wid = ID(wid.id, type=spec.w_type)
    else:
        wid = ID(wid.id, type=lv_obj_t)
    child_config = {**config, CONF_ID: wid}
    creator = await spec.obj_creator(parent, child_config)
    if spec.is_compound():
        # `get_ctor_args` was added after ESPHome 2026.10; compound widgets
        # that need no constructor arguments also work on the 2026.10 baseline.
        ctor_args = (
            await spec.get_ctor_args(child_config)
            if hasattr(spec, "get_ctor_args")
            else []
        )
        var = cg.new_Pvariable(wid, *ctor_args)
        lv_add(var.set_obj(creator))
        obj = MockObj(f"{var}->obj")
    else:
        var = cg.Pvariable(wid, creator)
        obj = var
    if strip:
        strip_theme(obj)
    widget = Widget.create(wid, var, spec, child_config)
    # The md3 specs strip the theme in on_create; the extra strip here would
    # emit a second `lv_obj_remove_style_all` for the same object.
    await spec.on_create(obj, child_config)
    await lvgl_widgets.set_obj_properties(widget, child_config)
    await add_widgets(widget, child_config)
    await spec.to_code(widget, child_config)
    return widget


async def make_child(
    parent: MockObj,
    name: str,
    spec: WidgetType,
    props: dict,
) -> MockObj:
    """Create one of a widget's own children from a declarative config dict.

    ``props`` uses the normal YAML style keys (``text``, ``align``,
    ``width`` …), so the standard validators run and the child ends up
    identical to a hand-written widget.
    """

    child_id = ID(name, type=lv_obj_t)
    var = cg.Pvariable(child_id, await spec.obj_creator(parent, props))
    strip_theme(var)
    # `set_obj_properties` wants the id (it names grid descriptors after it).
    config = {**props, CONF_ID: child_id}
    widget = Widget(var, spec, config)
    await spec.on_create(var, config)
    await lvgl_widgets.set_obj_properties(widget, config)
    await add_widgets(widget, config)
    await spec.to_code(widget, config)
    return var
