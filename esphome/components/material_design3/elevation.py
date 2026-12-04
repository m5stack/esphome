"""Material 3 elevation levels.

LVGL draws one blurred drop shadow per object, so each M3 level is approximated
with a single shadow instead of the key/ambient pair the spec describes. The
shadow has to be a drop shadow: the legacy `shadow_*` properties do not render
because LVGL disables its A8 mask until a drop shadow is used.

    - md3_card:
        variant: elevated
        elevation: 3        # 0..5, overrides the variant default

The M3 level itself is a visual token, not a colour, so it lives in code rather
than in the `material_design3:` token block.
"""

import esphome.config_validation as cv

from . import CONF_SHADOW

CONF_ELEVATION = "elevation"

# level -> (blur radius, y offset, shadow opacity)
_LEVELS = {
    0: (0, 0, 0.0),
    1: (8, 1, 0.15),
    2: (12, 2, 0.18),
    3: (16, 4, 0.20),
    4: (20, 6, 0.22),
    5: (28, 8, 0.24),
}

ELEVATION_LEVELS = tuple(_LEVELS)
elevation = cv.int_range(min=0, max=5)


def elevation_props(tokens: dict, level: int) -> dict:
    """Return the drop-shadow style properties of M3 elevation ``level``."""

    radius, offset_y, opacity = _LEVELS[level]
    if level == 0:
        return {"drop_shadow_opa": 0.0}
    return {
        "drop_shadow_color": tokens[CONF_SHADOW],
        "drop_shadow_opa": opacity,
        "drop_shadow_radius": radius,
        "drop_shadow_offset_x": 0,
        "drop_shadow_offset_y": offset_y,
    }
