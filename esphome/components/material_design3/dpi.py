"""Android-style density-independent pixels for the M3 widgets.

Android defines 1 dp as 1/160 inch. The physical density of a display is

    dpi = sqrt(width_px ** 2 + height_px ** 2) / diagonal_inches

so the number of pixels in one dp is ``dpi / 160``. A 5 inch 1280x720 panel is
about 294 dpi, i.e. 1 dp is 1.84 px.

The YAML keeps writing M3 sizes in dp (56, 40, 16, ...). When ``display_size``
is present, the helpers in this module multiply length style properties by that
factor at code generation. The display is taken from ``display:`` or, when the
configuration has exactly one display, detected automatically.
"""

import math
from typing import Any

import esphome.config_validation as cv
from esphome.const import (
    CONF_DIMENSIONS,
    CONF_DISPLAY,
    CONF_HEIGHT,
    CONF_ID,
    CONF_WIDTH,
)
from esphome.final_validate import full_config

from .. import display
from ..lvgl import widgets as lvgl_widgets
from . import get_state

CONF_DISPLAY_SIZE = "display_size"
CONF_DPI_FACTOR = "dpi_factor"

# All style keys that carry a length in pixels. Percentages, LV_SIZE_CONTENT
# strings, colours, opacities, flags, fonts and enums are deliberately absent.
# These keys can hold a percentage. ESPHome's size validator turns "100%" into
# the float 1.0 before codegen, while pixel values stay integers. A float here
# is therefore already a fraction and must not be multiplied by the dp factor.
PERCENT_LENGTH_PROPS = frozenset(
    {
        "width",
        "height",
        "min_width",
        "max_width",
        "min_height",
        "max_height",
        "x",
        "y",
        "transform_pivot_x",
        "transform_pivot_y",
    }
)

LENGTH_PROPS = frozenset(
    {
        "width",
        "height",
        "min_width",
        "max_width",
        "min_height",
        "max_height",
        "x",
        "y",
        "pad_top",
        "pad_bottom",
        "pad_left",
        "pad_right",
        "pad_row",
        "pad_column",
        "pad_all",
        "radius",
        "border_width",
        "outline_width",
        "shadow_width",
        "shadow_offset_x",
        "shadow_offset_y",
        "drop_shadow_radius",
        "drop_shadow_offset_x",
        "drop_shadow_offset_y",
        "arc_width",
        "line_width",
        "text_letter_space",
        "text_line_space",
        "text_outline_width",
        "text_shadow_width",
        "text_shadow_offset_x",
        "text_shadow_offset_y",
        "transform_pivot_x",
        "transform_pivot_y",
        "ext_click_area",
    }
)


def dp(value: float) -> int:
    """Convert a dp value to device pixels for the configured display."""

    factor = get_state().dpi_factor
    if factor == 1.0 or isinstance(value, bool) or not isinstance(value, (int, float)):
        return value
    return round(value * factor)


def scale_props(props: dict) -> dict:
    """Return a copy of a style/config dict with its length values scaled."""

    factor = get_state().dpi_factor
    if factor == 1.0:
        return props
    return {
        key: (
            round(value * factor)
            if key in LENGTH_PROPS
            and isinstance(value, int)
            and not isinstance(value, bool)
            or key in LENGTH_PROPS
            and isinstance(value, float)
            and key not in PERCENT_LENGTH_PROPS
            else value
        )
        for key, value in props.items()
    }


def scale_layout(layout: dict) -> dict:
    """Scale the spacing fields of a flex/grid layout config."""

    result = dict(layout)
    factor = get_state().dpi_factor
    if factor == 1.0:
        return result
    for key in (
        "pad_row",
        "pad_column",
        "pad_all",
        "pad_top",
        "pad_bottom",
        "pad_left",
        "pad_right",
    ):
        value = result.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            result[key] = round(value * factor)
    return result


def _display_dimensions(display_id, display_config: dict) -> tuple[int, int]:
    try:
        meta = display.get_display_metadata(display_id)
        if meta.width and meta.height:
            return meta.width, meta.height
    except (KeyError, TypeError):
        pass
    dimensions = display_config.get(CONF_DIMENSIONS, (0, 0))
    if isinstance(dimensions, dict):
        return dimensions.get(CONF_WIDTH, 0), dimensions.get(CONF_HEIGHT, 0)
    if isinstance(dimensions, tuple) and len(dimensions) == 2:
        return dimensions
    return display_config.get(CONF_WIDTH, 0), display_config.get(CONF_HEIGHT, 0)


def final_validate(config: dict) -> dict:
    """Resolve the display and store the dp scale factor before codegen."""

    display_size = config.get(CONF_DISPLAY_SIZE)
    if display_size is None:
        return config

    display_id = config.get(CONF_DISPLAY)
    fconf = full_config.get()
    displays = fconf.get("display", []) if fconf is not None else []
    display_config: dict[str, Any] | None = None
    if display_id is None:
        if len(displays) != 1:
            raise cv.Invalid(
                "material_design3.display_size needs exactly one display or an "
                "explicit display: id"
            )
        display_config = displays[0]
        display_id = display_config[CONF_ID]
    else:
        for entry in displays:
            if entry.get(CONF_ID) is display_id or entry.get(CONF_ID) == display_id:
                display_config = entry
                break
        display_config = display_config or {}

    width, height = _display_dimensions(display_id, display_config or {})
    if not width or not height:
        raise cv.Invalid(
            "material_design3.display_size could not determine the display "
            "resolution; set an explicit display: id or use a display driver "
            "that exposes dimensions"
        )

    dpi = math.hypot(width, height) / float(display_size)
    factor = dpi / 160.0
    get_state().dpi_factor = factor
    _scale_font_sizes(factor)
    return config


def _scale_font_sizes(factor: float) -> None:
    """Scale ESPHome's bitmap font sizes by the same dp factor.

    Fonts are generated at build time from TTF assets, so this has to mutate the
    validated font configurations before the font codegen runs. It applies to
    every ``font:`` entry, including the MDI icon faces and the keyboard face.
    """

    if factor == 1.0:
        return
    fconf = full_config.get()
    if fconf is None:
        return
    for font_config in fconf.get("font", []):
        size = font_config.get("size")
        if isinstance(size, int) and not isinstance(size, bool):
            font_config["size"] = max(1, round(size * factor))


_original_set_obj_properties = lvgl_widgets.set_obj_properties


async def _scaled_set_obj_properties(widget, config):
    if get_state().dpi_factor != 1.0 and isinstance(config, dict):
        config = scale_props(config)
    return await _original_set_obj_properties(widget, config)


def install_scale_patch() -> None:
    """Scale style props before LVGL applies them to any widget.

    This makes the user's existing ``width: 56`` / ``height: 42`` YAML values
    behave as dp values without having to repeat the conversion in every
    component. The patch only changes numeric length properties; percentages,
    colours, opacities and enum values pass through untouched.
    """

    if lvgl_widgets.set_obj_properties is _scaled_set_obj_properties:
        return
    lvgl_widgets.set_obj_properties = _scaled_set_obj_properties
