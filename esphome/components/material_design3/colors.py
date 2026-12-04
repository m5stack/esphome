"""Colour roles for widgets that accept a colour override.

Widgets normally paint with a fixed M3 role (a slider uses `primary`, a card
uses `surface-container-low`). A few surfaces need a colour that belongs to the
*content* rather than to the theme - a Home Assistant light is amber because of
its state, whatever the theme primary is - so their options accept either a
role name or a raw colour.

    - md3_slider:
        active_color: primary          # a role name
        track_color: "0xFFF3D7"        # or a raw 0xRRGGBB value

Keeping the mapping here means every widget resolves a role the same way, and a
role that the `material_design3:` block does not define fails at validation
time instead of rendering black.
"""

import esphome.config_validation as cv

from ..lvgl import lv_validation as lvalid
from . import (
    CONF_ERROR,
    CONF_INVERSE_ON_SURFACE,
    CONF_INVERSE_PRIMARY,
    CONF_INVERSE_SURFACE,
    CONF_ON_ERROR,
    CONF_ON_PRIMARY,
    CONF_ON_PRIMARY_CONTAINER,
    CONF_ON_SECONDARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE,
    CONF_OUTLINE_VARIANT,
    CONF_PRIMARY,
    CONF_PRIMARY_CONTAINER,
    CONF_SECONDARY_CONTAINER,
    CONF_SURFACE,
    CONF_SURFACE_CONTAINER,
    CONF_SURFACE_CONTAINER_HIGH,
    CONF_SURFACE_CONTAINER_HIGHEST,
    CONF_SURFACE_CONTAINER_LOW,
)

# role name -> token key. Only roles that exist in the `material_design3:`
# schema; a widget cannot name a role the theme does not carry.
ROLE_TOKENS = {
    "primary": CONF_PRIMARY,
    "on_primary": CONF_ON_PRIMARY,
    "primary_container": CONF_PRIMARY_CONTAINER,
    "on_primary_container": CONF_ON_PRIMARY_CONTAINER,
    "secondary_container": CONF_SECONDARY_CONTAINER,
    "on_secondary_container": CONF_ON_SECONDARY_CONTAINER,
    "surface": CONF_SURFACE,
    "surface_container": CONF_SURFACE_CONTAINER,
    "surface_container_low": CONF_SURFACE_CONTAINER_LOW,
    "surface_container_high": CONF_SURFACE_CONTAINER_HIGH,
    "surface_container_highest": CONF_SURFACE_CONTAINER_HIGHEST,
    "on_surface": CONF_ON_SURFACE,
    "on_surface_variant": CONF_ON_SURFACE_VARIANT,
    "outline": CONF_OUTLINE,
    "outline_variant": CONF_OUTLINE_VARIANT,
    "inverse_surface": CONF_INVERSE_SURFACE,
    "inverse_on_surface": CONF_INVERSE_ON_SURFACE,
    "inverse_primary": CONF_INVERSE_PRIMARY,
    "error": CONF_ERROR,
    "on_error": CONF_ON_ERROR,
}

COLOR_SCHEMA = cv.Any(cv.one_of(*ROLE_TOKENS, lower=True), lvalid.lv_color)


class RoleColor(int):
    """A colour that came from a theme role, remembering which one.

    The generated styles are shared and created once, so a colour scheme change
    has to be able to put a *different* value into the same style. Knowing the
    role is what makes that possible: `helpers.style()` records
    ``(style name, property, role)`` for every role colour it is given, and the
    `md3_scheme` action rewrites those properties from the other scheme.
    """

    role: str | None = None

    def __new__(cls, value: int, role: str | None = None):
        obj = super().__new__(cls, value)
        obj.role = role
        return obj


# The reverse of ROLE_TOKENS: a token key answers with the role that names it,
# so a widget that reads `tokens[CONF_SURFACE]` gets a role-tagged colour
# without going through `resolve()`.
TOKEN_ROLES = {token: role for role, token in ROLE_TOKENS.items()}


class TokenDict(dict):
    """The `material_design3:` tokens, answering with role-tagged colours.

    Every colour a widget paints comes from here, so tagging at the source is
    what lets `md3_scheme` rewrite *all* of them at run time rather than only
    the ones a widget passed through `resolve()`.
    """

    def __getitem__(self, key):
        value = super().__getitem__(key)
        role = TOKEN_ROLES.get(key)
        if role is None or not isinstance(value, int) or isinstance(value, bool):
            return value
        return RoleColor(value, role=role)


def resolve(tokens: dict, value) -> int:
    """Resolve a role name against the configured tokens.

    A raw colour passes through, but if it *is* one of the theme's colours it is
    tagged with that role: YAML writes colour overrides as substitutions
    (`container: ${ha_primarycontainer}`), which arrive here as plain integers,
    and a scheme change has to reach those too. Matching by value is exact for
    the token itself, which is what a substitution carries.
    """

    if isinstance(value, str):
        return RoleColor(tokens[ROLE_TOKENS[value]], role=value)
    if isinstance(value, int) and not isinstance(value, bool):
        for role, token_key in ROLE_TOKENS.items():
            if token_key in tokens and tokens[token_key] == value:
                return RoleColor(value, role=role)
    return value


def style_name(value) -> str:
    """A stable suffix for a style name, so two colours do not share a style."""

    return value if isinstance(value, str) else f"{value:06X}"
