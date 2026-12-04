"""Material 3 typography.

The `material_design3:` block names one font face per type-scale role. This module maps the
role names to those tokens, so a widget — or a YAML `md3_label:` — names a role
instead of a font id:

    - md3_label:
        role: headline_small
        text: "Living room"

`md3_label` is a label with the role's face and colour applied; the colour is a
M3 colour role (`on_surface`, `on_surface_variant`, …) and defaults to
`on_surface`.
"""

import esphome.config_validation as cv
from esphome.const import CONF_COLOR, CONF_TEXT

from ..const import CONF_ROLE
from ..lvgl.defines import CONF_MAIN, CONF_SCROLLBAR, CONF_SELECTED
from ..lvgl.lv_validation import lv_text
from ..lvgl.schemas import TEXT_SCHEMA
from ..lvgl.types import LvText
from ..lvgl.widgets import Widget, WidgetType
from . import (
    CONF_FONT_BODY_LARGE,
    CONF_FONT_BODY_MEDIUM,
    CONF_FONT_DISPLAY_SMALL,
    CONF_FONT_HEADLINE_MEDIUM,
    CONF_FONT_HEADLINE_SMALL,
    CONF_FONT_LABEL_LARGE,
    CONF_FONT_LABEL_MEDIUM,
    CONF_FONT_TITLE_LARGE,
    CONF_FONT_TITLE_MEDIUM,
    CONF_FONT_TITLE_SMALL,
    CONF_ON_PRIMARY,
    CONF_ON_PRIMARY_CONTAINER,
    CONF_ON_SECONDARY_CONTAINER,
    CONF_ON_SURFACE,
    CONF_ON_SURFACE_VARIANT,
    CONF_OUTLINE,
    CONF_PRIMARY,
    get_tokens,
)
from .helpers import add_style, disable_default_theme, drop_none, strip_theme, style

CONF_MD3_LABEL = "md3_label"

BODY_MEDIUM = "body_medium"

# role -> token key. One entry per M3 type-scale role the bundled faces cover;
# display_large/medium and headline_large would need faces this project does
# not ship, and a role whose token is unset simply leaves the font inherited.
TYPE_SCALE = {
    "display_small": CONF_FONT_DISPLAY_SMALL,
    "headline_medium": CONF_FONT_HEADLINE_MEDIUM,
    "headline_small": CONF_FONT_HEADLINE_SMALL,
    "title_large": CONF_FONT_TITLE_LARGE,
    "title_medium": CONF_FONT_TITLE_MEDIUM,
    "title_small": CONF_FONT_TITLE_SMALL,
    "body_large": CONF_FONT_BODY_LARGE,
    "body_medium": CONF_FONT_BODY_MEDIUM,
    "label_large": CONF_FONT_LABEL_LARGE,
    "label_medium": CONF_FONT_LABEL_MEDIUM,
}

ROLES = tuple(TYPE_SCALE)

# colour role -> token key. These are the foreground roles M3 text uses.
COLOR_ROLES = {
    "on_surface": CONF_ON_SURFACE,
    "on_surface_variant": CONF_ON_SURFACE_VARIANT,
    "primary": CONF_PRIMARY,
    "on_primary": CONF_ON_PRIMARY,
    "on_primary_container": CONF_ON_PRIMARY_CONTAINER,
    "on_secondary_container": CONF_ON_SECONDARY_CONTAINER,
    "outline": CONF_OUTLINE,
}


def font(tokens: dict, role: str, *fallback_roles: str):
    """Return the configured face for a type-scale ``role`` (or ``None``).

    ``fallback_roles`` are tried in order when ``role`` names no face, so a
    widget that needs a specific role for its metrics still gets a sensible one
    from a configuration that only names a couple of roles.
    """

    for name in (role, *fallback_roles):
        if (face := tokens.get(TYPE_SCALE[name])) is not None:
            return face
    return None


def role_props(tokens: dict, role: str, colour_role: str | None = None) -> dict:
    """Return the style properties of a type-scale role."""

    props = {"text_font": font(tokens, role)}
    if colour_role is not None:
        props["text_color"] = tokens[COLOR_ROLES[colour_role]]
    return drop_none(props)


MD3_LABEL_SCHEMA = cv.Schema(
    {
        **TEXT_SCHEMA,
        cv.Optional(CONF_ROLE, default=BODY_MEDIUM): cv.one_of(*ROLES, lower=True),
        cv.Optional(CONF_COLOR, default="on_surface"): cv.one_of(
            *COLOR_ROLES, lower=True
        ),
    }
)


class Md3LabelType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_LABEL,
            LvText("lv_label_t"),
            (CONF_MAIN, CONF_SCROLLBAR, CONF_SELECTED),
            MD3_LABEL_SCHEMA,
            lv_name="label",
            # Role and colour are baked into one style, so they are creation
            # options; only the text itself changes at run time.
            modify_schema=dict(TEXT_SCHEMA),
        )

    def get_uses(self) -> tuple:
        return ("label",)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        role = config[CONF_ROLE]
        colour = config[CONF_COLOR]
        strip_theme(var)
        disable_default_theme(var)
        add_style(
            var,
            await style(
                f"md3_label_{role}_{colour}",
                role_props(tokens, role, colour),
            ).get_var(),
        )

    async def to_code(self, w: Widget, config: dict) -> None:
        if (text := config.get(CONF_TEXT)) is not None:
            await w.set_property(CONF_TEXT, await lv_text.process(text))


md3_label_spec = Md3LabelType()
