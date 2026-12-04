"""Material Design 3 tokens for the `md3_*` LVGL widgets.

The component emits no code of its own. `material_design3:` carries the design tokens
(colour roles and font faces); the widget modules in this package turn them
into LVGL styles and register themselves as LVGL widget types, so they can be
used under `lvgl: widgets:` exactly like a built-in widget.

The block is also what makes the widgets available: ESPHome only imports a
component module when the config mentions it, and importing this package is
what registers the widget types.
"""

from dataclasses import dataclass, field

from esphome import automation
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_DISPLAY, CONF_ON_ERROR
from esphome.core import CORE, CoroPriority, coroutine_with_priority

from .. import display
from ..lvgl import lv_validation as lvalid

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["lvgl"]

DOMAIN = "material_design3"

# Colour roles — the subset used by the widgets implemented so far.
CONF_PRIMARY = "primary"
CONF_ON_PRIMARY = "on_primary"
CONF_PRIMARY_CONTAINER = "primary_container"
CONF_ON_PRIMARY_CONTAINER = "on_primary_container"
CONF_SECONDARY_CONTAINER = "secondary_container"
CONF_ON_SECONDARY_CONTAINER = "on_secondary_container"
CONF_SURFACE = "surface"
CONF_SURFACE_CONTAINER = "surface_container"
CONF_SURFACE_CONTAINER_LOW = "surface_container_low"
CONF_SURFACE_CONTAINER_HIGH = "surface_container_high"
CONF_SURFACE_CONTAINER_HIGHEST = "surface_container_highest"
CONF_ON_SURFACE = "on_surface"
CONF_ON_SURFACE_VARIANT = "on_surface_variant"
CONF_OUTLINE = "outline"
CONF_OUTLINE_VARIANT = "outline_variant"
CONF_SHADOW = "shadow"
CONF_DISPLAY_SIZE = "display_size"
CONF_INVERSE_SURFACE = "inverse_surface"
CONF_INVERSE_ON_SURFACE = "inverse_on_surface"
CONF_INVERSE_PRIMARY = "inverse_primary"
CONF_ERROR = "error"

# Focus indicator: a 2dp ring around the focused widget. Off by default — the
# ring is a deliberate design choice, and it changes the look of every widget.
CONF_FOCUS_RING = "focus_ring"

# Font faces — optional, a widget leaves the face untouched when it is unset.
# One token per Material 3 type-scale role, named after the role.
CONF_FONT_DISPLAY_SMALL = "font_display_small"  # 32sp (M3: 36sp)
CONF_FONT_HEADLINE_MEDIUM = "font_headline_medium"  # 28sp
CONF_FONT_HEADLINE_SMALL = "font_headline_small"  # 24sp
CONF_FONT_TITLE_LARGE = "font_title_large"  # 22sp
CONF_FONT_TITLE_MEDIUM = "font_title_medium"  # 16sp / 500
CONF_FONT_TITLE_SMALL = "font_title_small"  # 14sp / 500
CONF_FONT_BODY_LARGE = "font_body_large"  # 16sp
CONF_FONT_BODY_MEDIUM = "font_body_medium"  # 14sp
CONF_FONT_LABEL_LARGE = "font_label_large"  # 14sp / 500
CONF_FONT_LABEL_MEDIUM = "font_label_medium"  # 12sp / 500
CONF_FONT_KEYBOARD = "font_keyboard"  # merged Google Sans + LV_SYMBOL_* glyphs
CONF_FONT_ICON_18 = "font_icon_18"
CONF_FONT_ICON = "font_icon"  # 24dp

# Material 3 baseline light scheme (https://m3.material.io/styles/color/roles)
_BASE_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_PRIMARY, default=0x6750A4): lvalid.lv_color,
        cv.Optional(CONF_ON_PRIMARY, default=0xFFFFFF): lvalid.lv_color,
        cv.Optional(CONF_PRIMARY_CONTAINER, default=0xEADDFF): lvalid.lv_color,
        cv.Optional(CONF_ON_PRIMARY_CONTAINER, default=0x22005D): lvalid.lv_color,
        cv.Optional(CONF_SECONDARY_CONTAINER, default=0xE8DEF8): lvalid.lv_color,
        cv.Optional(CONF_ON_SECONDARY_CONTAINER, default=0x1D192B): lvalid.lv_color,
        cv.Optional(CONF_SURFACE, default=0xFFFBFF): lvalid.lv_color,
        cv.Optional(CONF_SURFACE_CONTAINER, default=0xF3EDF7): lvalid.lv_color,
        cv.Optional(CONF_SURFACE_CONTAINER_LOW, default=0xF7F2FA): lvalid.lv_color,
        cv.Optional(CONF_SURFACE_CONTAINER_HIGH, default=0xECE6F0): lvalid.lv_color,
        cv.Optional(CONF_SURFACE_CONTAINER_HIGHEST, default=0xE6E0E9): lvalid.lv_color,
        cv.Optional(CONF_ON_SURFACE, default=0x1D1B20): lvalid.lv_color,
        cv.Optional(CONF_ON_SURFACE_VARIANT, default=0x49454F): lvalid.lv_color,
        cv.Optional(CONF_OUTLINE, default=0x79747E): lvalid.lv_color,
        cv.Optional(CONF_OUTLINE_VARIANT, default=0xCAC4D0): lvalid.lv_color,
        cv.Optional(CONF_SHADOW, default=0x000000): lvalid.lv_color,
        cv.Optional(CONF_INVERSE_SURFACE, default=0x313033): lvalid.lv_color,
        cv.Optional(CONF_INVERSE_ON_SURFACE, default=0xF4EFF4): lvalid.lv_color,
        cv.Optional(CONF_INVERSE_PRIMARY, default=0xCFBCFF): lvalid.lv_color,
        cv.Optional(CONF_ERROR, default=0xB3261E): lvalid.lv_color,
        cv.Optional(CONF_ON_ERROR, default=0xFFFFFF): lvalid.lv_color,
        cv.Optional(CONF_FOCUS_RING, default=False): cv.boolean,
        cv.Optional(CONF_FONT_DISPLAY_SMALL): lvalid.lv_font,
        cv.Optional(CONF_FONT_HEADLINE_MEDIUM): lvalid.lv_font,
        cv.Optional(CONF_FONT_HEADLINE_SMALL): lvalid.lv_font,
        cv.Optional(CONF_FONT_TITLE_LARGE): lvalid.lv_font,
        cv.Optional(CONF_FONT_TITLE_MEDIUM): lvalid.lv_font,
        cv.Optional(CONF_FONT_TITLE_SMALL): lvalid.lv_font,
        cv.Optional(CONF_FONT_BODY_LARGE): lvalid.lv_font,
        cv.Optional(CONF_FONT_BODY_MEDIUM): lvalid.lv_font,
        cv.Optional(CONF_FONT_LABEL_LARGE): lvalid.lv_font,
        cv.Optional(CONF_FONT_LABEL_MEDIUM): lvalid.lv_font,
        cv.Optional(CONF_FONT_KEYBOARD): lvalid.lv_font,
        cv.Optional(CONF_FONT_ICON_18): lvalid.lv_font,
        cv.Optional(CONF_FONT_ICON): lvalid.lv_font,
        cv.Optional(CONF_DISPLAY_SIZE): cv.float_with_unit(
            "display size", r'(in|inch|inches|")?', optional_unit=True
        ),
        cv.Optional(CONF_DISPLAY): cv.use_id(display.Display),
    }
)


@dataclass
class Md3State:
    """Code-generation state for one configuration run.

    ESPHome resets ``CORE.data`` between runs; module-level dictionaries would
    leak from one config/build to the next.
    """

    tokens: dict = field(default_factory=dict)
    # The same roles for the dark scheme; empty means "dark == light".
    dark_tokens: dict = field(default_factory=dict)
    bodies: dict = field(default_factory=dict)
    search_views: dict = field(default_factory=dict)
    # nav container id -> destination ids, so the scaffold can re-apply a nav
    # variant at run time without knowing the YAML that built it.
    nav_destinations: dict = field(default_factory=dict)
    theme_flag_emitted: bool = False
    motion_helpers_emitted: bool = False
    dpi_factor: float = 1.0


def get_state() -> Md3State:
    """Return the per-run state, creating it on first use."""

    if (state := CORE.data.get(DOMAIN)) is None:
        state = Md3State()
        CORE.data[DOMAIN] = state
    return state


def _store_tokens(config: dict) -> dict:
    from .colors import TokenDict

    get_state().tokens = TokenDict(config)
    get_state().dark_tokens = config.get(CONF_DARK) or {}
    return config


# The dark scheme carries the same roles as the light one. Anything left out
# keeps the light value, so a partial dark block is a valid (if flat) scheme.
DARK_ROLE_CONFS = (
    CONF_PRIMARY,
    CONF_ON_PRIMARY,
    CONF_PRIMARY_CONTAINER,
    CONF_ON_PRIMARY_CONTAINER,
    CONF_SECONDARY_CONTAINER,
    CONF_ON_SECONDARY_CONTAINER,
    CONF_SURFACE,
    CONF_SURFACE_CONTAINER,
    CONF_SURFACE_CONTAINER_LOW,
    CONF_SURFACE_CONTAINER_HIGH,
    CONF_SURFACE_CONTAINER_HIGHEST,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE,
    CONF_OUTLINE_VARIANT,
    CONF_SHADOW,
    CONF_INVERSE_SURFACE,
    CONF_INVERSE_ON_SURFACE,
    CONF_INVERSE_PRIMARY,
    CONF_ERROR,
    CONF_ON_ERROR,
    CONF_FOCUS_RING,
)

CONF_DARK = "dark"

DARK_SCHEMA = cv.Schema({cv.Optional(key): lvalid.lv_color for key in DARK_ROLE_CONFS})

_BASE_SCHEMA = _BASE_SCHEMA.extend({cv.Optional(CONF_DARK): DARK_SCHEMA})

CONFIG_SCHEMA = cv.All(_BASE_SCHEMA, _store_tokens)


def get_tokens() -> dict:
    """Return the validated `material_design3:` tokens."""

    if not (tokens := get_state().tokens):
        raise cv.Invalid(
            "The 'material_design3:' block is required by every md3_* widget; add it at the "
            "top level of the configuration."
        )
    return tokens


# Importing the widget modules registers them with the LVGL component. They
# import from this module, so the import has to stay below the schema.
# pylint: disable=wrong-import-position
# DPI/dp support: final validation stores the factor, the patch applies it to
# numeric length properties for every widget in a scaled md3 configuration.
from . import (  # noqa: E402
    app_bar as _app_bar,  # noqa: F401
    button as _button,  # noqa: F401
    card as _card,  # noqa: F401
    checkbox as _checkbox,  # noqa: F401
    circular_progress as _circular_progress,  # noqa: F401
    containment as _containment,  # noqa: F401
    dialog as _dialog,  # noqa: F401
    dpi as _dpi,  # noqa: E402
    entity_card as _entity_card,  # noqa: F401
    keyboard as _keyboard,  # noqa: F401
    loading as _loading,  # noqa: F401
    nav_rail as _nav_rail,  # noqa: F401
    progress as _progress,  # noqa: F401
    roller as _roller,  # noqa: F401
    scaffold as _scaffold,  # noqa: F401
    search as _search,  # noqa: F401
    select as _select,  # noqa: F401
    slider as _slider,  # noqa: F401
    snackbar as _snackbar,  # noqa: F401
    status_bar as _status_bar,  # noqa: F401
    switch as _switch,  # noqa: F401
    tabs as _tabs,  # noqa: F401
    text_field as _text_field,  # noqa: F401
    typography as _typography,  # noqa: F401
)

# pylint: enable=wrong-import-position

FINAL_VALIDATE_SCHEMA = _dpi.final_validate
_dpi.install_scale_patch()


# ── Runtime colour scheme ────────────────────────────────────────────────────
# Every md3_* style is generated once from the light tokens and shared, so a
# scheme change rewrites those styles in place. `helpers.style()` remembers the
# properties of each style, and `colors.resolve()` tags every role-derived
# colour with the role it came from; together they let this emit a table of
# (style, property, role) that `material_design3::scheme::apply()` walks at run time.

# Style property -> the enum in scheme.h. Only role-driven colour properties.
PROP_IDS = {
    "bg_color": "BG_COLOR",
    "text_color": "TEXT_COLOR",
    "border_color": "BORDER_COLOR",
    "outline_color": "OUTLINE_COLOR",
    "line_color": "LINE_COLOR",
    "arc_color": "ARC_COLOR",
    "shadow_color": "SHADOW_COLOR",
    "drop_shadow_color": "DROP_SHADOW_COLOR",
}


def _style_ref(var) -> str:
    """The C++ name of a style variable (`MockObj` or plain string)."""

    return getattr(var, "base", None) or str(var)


async def _emit_scheme_table():
    from esphome.components.lvgl.styles import LVStyle
    from esphome.cpp_generator import RawExpression

    from .colors import ROLE_TOKENS
    from .helpers import scheme_styles

    state = get_state()
    tokens = state.tokens or {}
    dark_tokens = state.dark_tokens or {}
    if not tokens:
        return

    styles = scheme_styles()
    roles = sorted(
        {
            value.role
            for props in styles.values()
            for value in props.values()
            if getattr(value, "role", None)
        }
    )
    if not roles:
        return
    role_ids = {role: index for index, role in enumerate(roles)}

    entries: list[tuple[str, str, int]] = []
    for name, props in styles.items():
        var = await LVStyle.get_style(name).get_var()
        ref = _style_ref(var)
        for prop, value in props.items():
            enum = PROP_IDS.get(prop)
            role = getattr(value, "role", None)
            if enum is None or role is None:
                continue
            entries.append((ref, enum, role_ids[role]))
    if not entries:
        return

    def value_of(role: str, table: dict) -> int:
        key = ROLE_TOKENS[role]
        return int(table.get(key, tokens.get(key, 0)))

    light = ", ".join(f"0x{value_of(role, tokens):06X}" for role in roles)
    dark = ", ".join(f"0x{value_of(role, dark_tokens or tokens):06X}" for role in roles)
    rows = ",\n    ".join(
        f"{{{ref}, material_design3::scheme::{enum}, {role}}}"
        for ref, enum, role in entries
    )
    header = (
        '#include "esphome/components/material_design3/scheme.h"\n'
        f"static const uint32_t md3_scheme_light[] = {{{light}}};\n"
        f"static const uint32_t md3_scheme_dark[] = {{{dark}}};\n"
        "static const material_design3::scheme::Entry md3_scheme_table[] = {\n    "
        + rows
        + ",\n};\n"
        "namespace {\n"
        "const bool md3_scheme_ready = (material_design3::scheme::configure("
        f"md3_scheme_table, {len(entries)}, md3_scheme_light, md3_scheme_dark, {len(roles)}"
        "), true);\n"
        "}\n"
    )
    cg.add_global(RawExpression(header))


@automation.register_action(
    "md3_scheme",
    automation.StatelessLambdaAction,
    cv.Schema({cv.Optional(CONF_DARK, default=True): cv.boolean}),
    synchronous=True,
)
async def md3_scheme_to_code(config, action_id, template_arg, args):
    from esphome.components.lvgl.lvcode import LambdaContext
    from esphome.cpp_generator import RawStatement

    async with LambdaContext(parameters=args, where=action_id) as context:
        dark = "true" if config[CONF_DARK] else "false"
        # Two passes: the shared styles first, then the colours a widget sets
        # itself. `remap_widgets` finds the panel through note_display(), which
        # every md3 widget calls as it is created.
        cg.add(RawStatement(f"material_design3::scheme::apply({dark});"))
        cg.add(RawStatement(f"material_design3::scheme::remap_widgets({dark});"))
    lambda_ = await context.get_lambda()
    return automation.new_lambda_pvariable(
        action_id, lambda_, automation.StatelessLambdaAction, template_arg
    )


# The scheme table has to be emitted after every widget has created its styles,
# so it runs at the last coroutine priority rather than with the other
# component code.
@coroutine_with_priority(CoroPriority.FINAL)
async def to_code(config):
    await _emit_scheme_table()
