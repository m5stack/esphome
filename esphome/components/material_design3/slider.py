"""`md3_slider` — a Material 3 slider with a notched or dotted handle.

    - md3_slider:
        id: brightness
        size: l                 # xs | s | m | l | xl
        shape: tile             # tile | pill
        value: 70
        on_value: [...]

    - md3_slider:
        id: playhead
        size: xs                # 4 dp: a media progress line
        handle: dot
        handle_size: 14
        min_value: 0
        max_value: 1000

The widget *is* an LVGL slider, so `value`, `min_value`, `max_value`, `mode`,
`animated`, `on_value` and the update actions work as they do for `slider:`.

## The look

The track is a rounded bar and the filled part runs up to the handle. `handle`
picks how the handle reads:

| `handle` | the handle | reads as |
| --- | --- | --- |
| `notch` (default) | a short vertical grip *inside* the fill, in the surface colour | a slot cut through the fill: settings, volume |
| `dot` | a circle, taller than the track, centred on the value | something to grab: a media playhead |

`notch` — the track, the fill and the notch in the surface colour:

```
┌──────────────────────────────────────────┐
│███████████████████████████ ▮             │   fill, notch, empty track
└──────────────────────────────────────────┘
```

`dot` — a 4 dp playhead with a 14 dp dot overhanging it:

```
┌──────────────────────────────────────────┐
│                                ●         │   fill, dot, empty track
└──────────────────────────────────────────┘
```

Three things follow from the notched shape, and they are why the paint is not
the plain LVGL slider:

* the fill's moving end has its own rounding, smaller than the track's, so a
  fill never reads as a stray pill;
* the fill keeps a floor width (the "smallest piece"), so 1 % shows a handle
  instead of a sliver, and the notch always sits inside the fill;
* the notch is centred on the value, which means the fill runs a fixed margin
  past it instead of ending at the value itself.

A dotted handle needs none of that: the fill ends *under* the dot, so the
moving end is hidden and the dot carries the eye on its own.

`shape` picks the two families this component is used in:

| `shape` | track corner | fill end | reads as |
| --- | --- | --- | --- |
| `pill` | half the height | half the height | a regular slider in a row: settings, media volume |
| `tile` | 40 % of the height | a quarter of the height | a slab that fills a card: a light's brightness |

`size` sets the track height; `xs` 4, `s` 16, `m` 24, `l` 40, `xl` 56 dp. `xs`
is the media playhead: a hairline, with the dot above providing the target.

`handle_size` is the diameter of a `dot` in dp (14 by default). It is the one
measure that makes the widget taller than its track, so a dotted slider is
`handle_size` tall and the track is drawn centred inside it — at `xs` that is
4 dp of line inside 14 dp of box, and the layout of a page does not have to
know.

## Colours

`active_color` paints the fill, `track_color` the empty track at
`track_opacity` (0.32 by default: the same hue, dimmed, the way a light's
brightness bar reads), and the knob colour (`notch_color`) the handle, which
for a notch should be the surface behind the slider — the notch is a cut-out,
so it disappears into the card. A dot defaults to the active colour instead: it
stands on the track rather than in it.

A light tile carries the entity's own colour instead of the theme primary:

    - md3_slider:
        size: l
        shape: tile
        active_color: "0xFFB575"
        track_color: "0xFFB575"
        track_opacity: 0.26
        notch_color: "0x3A2A20"

## Composition

A settings row is a flex row of an icon label, a name label, the slider
(growing into the free space) and a value label:

    - obj:
        layout: {type: flex, flex_flow: ROW, flex_align_cross: CENTER}
        pad_column: 14
        widgets:
          - md3_label: {text: "Brightness", color: on_surface}
          - md3_slider: {id: brightness, size: m, value: 80, flex_grow: 1}
          - md3_label: {id: brightness_value, text: "80 %", color: on_surface_variant}

A light tile is the same slider inside the card that names the entity:

    - obj:
        bg_color: "0x3A2A20"
        pad_all: 16
        radius: 26
        layout: {type: flex, flex_flow: COLUMN}
        widgets:
          - md3_label: {text: "Kitchen", color: on_surface}
          - md3_slider:
              size: l
              shape: tile
              value: 89
              active_color: "0xFFB575"
              track_color: "0xFFB575"
              track_opacity: 0.26
              notch_color: "0x3A2A20"

The value label is not part of the slider; feed it from the slider's own
`on_value:` automation, which keeps a slider and a readout independent.

## What the component owns

The track, the fill and the handle — and their rounding — are painted by the
component in a `DRAW_POST` handler, so `main`, `indicator:` and `knob:` no
longer paint: they carry the three *colours* and nothing else, and the object
itself carries no background. A `bg_color:` set on any of the three parts still
takes effect (the paint reads it), a `bg_opa:` does not. The track has to be
painted here for the dotted handle: the widget is taller than its track, and
LVGL would otherwise fill that whole height with the object's background.

Disabled sliders follow the M3 treatment: the track at 12 % on-surface, the fill
at 38 %, and the handle keeps its colour, so a notch still reads as a slot cut
through the fill and a dot still reads as the handle. A disabled fill is painted
in one pass (a translucent fill drawn twice would darken where the two rounded
rects meet).

Not modelled here: `mode: SYMMETRICAL` (the fill is drawn from the start) and
right-to-left layouts.
"""

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_SIZE
from esphome.core import TimePeriodMilliseconds
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import (
    CONF_EXT_CLICK_AREA,
    CONF_INDICATOR,
    CONF_KNOB,
    CONF_MAIN,
    add_lv_use,
)
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.slider import slider_spec
from . import CONF_ON_SURFACE, get_tokens, motion
from .colors import COLOR_SCHEMA, resolve, style_name
from .dpi import dp
from .helpers import (
    add_style,
    disable_default_theme,
    focus_enabled,
    focus_ring,
    strip_theme,
    style,
)

CONF_MD3_SLIDER = "md3_slider"
CONF_SHAPE = "shape"
CONF_HANDLE = "handle"
CONF_HANDLE_SIZE = "handle_size"
CONF_ACTIVE_COLOR = "active_color"
CONF_TRACK_COLOR = "track_color"
CONF_TRACK_OPACITY = "track_opacity"
CONF_NOTCH_COLOR = "notch_color"

EXTRA_SMALL = "xs"
SMALL = "s"
MEDIUM = "m"
LARGE = "l"
EXTRA_LARGE = "xl"

# size -> track height in dp
SIZES = {EXTRA_SMALL: 4, SMALL: 16, MEDIUM: 24, LARGE: 40, EXTRA_LARGE: 56}

PILL = "pill"
TILE = "tile"
SHAPES = (PILL, TILE)

NOTCH = "notch"
DOT = "dot"
HANDLES = (NOTCH, DOT)

# Diameter of a dot in dp. Small enough to read as a handle on a hairline
# track, large enough to sit under a fingertip with the ext click area.
DOT_SIZE = 14

# The empty track is the active colour dimmed: a light's own colour, not a
# second theme role.
TRACK_OPACITY = 0.32
# The notch: a tenth of the track height wide (3dp on the thinnest track), a
# little under half as tall as the track.
NOTCH_WIDTH_PERCENT = 10
NOTCH_HEIGHT_PERCENT = 42
NOTCH_MIN_WIDTH = 3
# Every track is at least this tall to the finger, however thin it is drawn.
TOUCH_TARGET = 48

# M3 disabled treatment: 12 % track, 38 % fill and notch.
DISABLED_TRACK_OPACITY = 0.12
DISABLED_FILL_OPACITY = 0.38

MD3_SLIDER_SCHEMA = slider_spec.schema.extend(
    {
        cv.Optional(CONF_SIZE, default=MEDIUM): cv.one_of(*SIZES, lower=True),
        cv.Optional(CONF_SHAPE, default=PILL): cv.one_of(*SHAPES, lower=True),
        cv.Optional(CONF_HANDLE, default=NOTCH): cv.one_of(*HANDLES, lower=True),
        # Only a dot uses it; a notch is derived from the track height.
        cv.Optional(CONF_HANDLE_SIZE, default=DOT_SIZE): cv.positive_int,
        cv.Optional(CONF_ACTIVE_COLOR, default="primary"): COLOR_SCHEMA,
        # Unset: the active colour, dimmed by `track_opacity`.
        cv.Optional(CONF_TRACK_COLOR): COLOR_SCHEMA,
        cv.Optional(CONF_TRACK_OPACITY, default=TRACK_OPACITY): cv.percentage,
        # Unset: the surface for a notch (a cut-out through the fill), the
        # active colour for a dot (a handle standing on the track).
        cv.Optional(CONF_NOTCH_COLOR): COLOR_SCHEMA,
    }
)


def metrics(size: str, shape: str, handle: str, handle_size: int) -> dict[str, int]:
    """Return the paint geometry of one slider, in dp.

    The two shapes differ only in how round the track and the moving end of the
    fill are; everything else follows from those two radii. A dot is the only
    thing that makes the widget taller than its track.
    """

    track = SIZES[size]
    if shape == TILE:
        radius, end_radius = round(track * 2 / 5), round(track / 4)
    else:
        radius = end_radius = track // 2
    is_dot = handle == DOT
    return {
        "track": track,
        "height": max(track, handle_size) if is_dot else track,
        "radius": radius,
        "end_radius": end_radius,
        "notch_width": max(NOTCH_MIN_WIDTH, round(track * NOTCH_WIDTH_PERCENT / 100)),
        "notch_height": round(track * NOTCH_HEIGHT_PERCENT / 100),
        "handle_size": handle_size if is_dot else 0,
    }


def _fill_and_handle(geometry: dict[str, int], handle: str) -> tuple[str, str, str]:
    """Return the three sections of the paint that depend on the handle kind.

    The first is the margin the handle needs at either end, the second the fill,
    the third the handle itself. They are text rather than branches inside the
    handler because the sizes are baked per instance anyway, and a branch would
    only hide which pixels each kind draws.
    """

    radius = dp(geometry["radius"])
    end_radius = dp(geometry["end_radius"])
    band_bottom = "band_bottom"

    if handle == DOT:
        half = dp(geometry["handle_size"]) // 2
        margins = f"""\
  /* Half a dot at either end, so the dot stays inside the track at 0 % and at
     100 %. */
  const int32_t margin = {half};
  const int32_t low = margin;
  const int32_t high = width - margin;"""
        fill = f"""\
  /* The fill ends under the dot, so its moving end needs no rounding of its
     own; nothing is drawn at the minimum. */
  const int32_t fill = value <= lowest ? 0 : (handle_x > width ? width : handle_x);
  if (fill > 0) {{
    dsc.radius = {radius};
    const lv_area_t body = {{area.x1, band_top, area.x1 + fill - 1, {band_bottom}}};
    lv_draw_rect(layer, &dsc, &body);
  }}"""
        handle_code = f"""\
  /* The dot: one circle, centred on the value and on the track. */
  dsc.bg_color = lv_obj_get_style_bg_color(obj, LV_PART_KNOB);
  dsc.bg_opa = LV_OPA_COVER;
  dsc.radius = {half};
  const int32_t dot_x = area.x1 + handle_x - {half};
  const int32_t dot_y = area.y1 + (height - {dp(geometry["handle_size"])}) / 2;
  const lv_area_t dot = {{dot_x, dot_y, dot_x + {dp(geometry["handle_size"])} - 1,
                          dot_y + {dp(geometry["handle_size"])} - 1}};
  lv_draw_rect(layer, &dsc, &dot);"""
        return margins, fill, handle_code

    notch_width = dp(geometry["notch_width"])
    notch_height = dp(geometry["notch_height"])
    notch_half = notch_width // 2
    margins = f"""\
  /* The fill's moving end is smaller than the track's, but the smallest piece
     it can show is the two radii together. */
  const int32_t end_radius = {end_radius};
  const int32_t min_fill = radius + end_radius;
  const int32_t margin = min_fill / 2;
  const int32_t low = min_fill - margin;
  const int32_t high = width - margin;"""
    fill = f"""\
  /* The fill runs a margin past the notch and keeps the smallest piece at
     low values; nothing is drawn at the minimum. */
  const int32_t fill = value <= lowest ? 0 : (handle_x + margin > width ? width : handle_x + margin);
  if (fill > 0) {{
    dsc.radius = radius;
    const lv_area_t body = {{area.x1, band_top, area.x1 + fill - 1, {band_bottom}}};
    lv_draw_rect(layer, &dsc, &body);
    /* The moving end: one more rounded rect, with its own smaller radius,
       drawn over the body. A disabled fill is translucent, and two passes
       over the same pixels would darken the overlap, so it keeps the track's
       radius and one pass. */
    if (!disabled) {{
      dsc.radius = end_radius;
      const lv_area_t end = {{area.x1 + (fill > 2 * end_radius ? fill - 2 * end_radius : 0), band_top,
                              area.x1 + fill - 1, {band_bottom}}};
      lv_draw_rect(layer, &dsc, &end);
    }}
  }}"""
    handle_code = f"""\
  if (value > lowest) {{
    dsc.bg_color = lv_obj_get_style_bg_color(obj, LV_PART_KNOB);
    dsc.bg_opa = LV_OPA_COVER;
    const int32_t notch_left = area.x1 + handle_x - {notch_half};
    const int32_t notch_top = band_top + (band_height - {notch_height}) / 2;
    dsc.radius = {notch_half};
    const lv_area_t notch = {{notch_left, notch_top, notch_left + {notch_width} - 1,
                              notch_top + {notch_height} - 1}};
    lv_draw_rect(layer, &dsc, &notch);
  }}"""
    return margins, fill, handle_code


def paint(
    var,
    geometry: dict[str, int],
    handle: str,
    track_opa: int,
    disabled_track_opa: int,
    disabled_fill_opa: int,
) -> str:
    """Return the `DRAW_POST` handler that paints the track, the fill and the handle.

    LVGL's slider already gives the touch handling, the value and the events;
    it cannot give the fill a rounding of its own, keep the notch inside the
    fill, or draw a handle taller than the object it belongs to, so the visible
    parts are drawn here. The native indicator and knob stay in the widget (they
    own the geometry and the styles this paint reads) with a zero opacity.
    """

    radius = dp(geometry["radius"])
    band_height = dp(geometry["track"])
    margins, fill, handle_code = _fill_and_handle(geometry, handle)
    return f"""lv_obj_add_event_cb({var}, [](lv_event_t * e) {{
  auto * obj = static_cast<lv_obj_t *>(lv_event_get_current_target(e));
  lv_layer_t * layer = lv_event_get_layer(e);
  lv_area_t area;
  lv_obj_get_coords(obj, &area);
  const int32_t width = lv_area_get_width(&area);
  const int32_t height = lv_area_get_height(&area);
  const int32_t lowest = lv_slider_get_min_value(obj);
  const int32_t highest = lv_slider_get_max_value(obj);
  const int32_t value = lv_slider_get_value(obj);
  if (width < 4 || height < 4 || highest <= lowest) return;

  /* Fixed per instance: the track's radius and the band it is drawn on. The
     band is centred, so a handle taller than the track does not move the line. */
  const int32_t radius = {radius};
  const int32_t band_height = {band_height};
  const int32_t band_top = area.y1 + (height - band_height) / 2;
  const int32_t band_bottom = band_top + band_height - 1;

{margins}

  /* The handle sits on the value, between the first and the last position. */
  int32_t handle_x = low;
  if (high > low && value > lowest)
    handle_x = low + static_cast<int32_t>(static_cast<int64_t>(value - lowest) * (high - low) /
                                        (highest - lowest));

  lv_draw_rect_dsc_t dsc;
  lv_draw_rect_dsc_init(&dsc);
  dsc.border_width = 0;
  dsc.shadow_width = 0;
  const bool disabled = lv_obj_has_state(obj, LV_STATE_DISABLED);

  /* The track. The widget carries no background of its own, because it can be
     taller than the track it holds. */
  dsc.radius = radius;
  dsc.bg_color = lv_obj_get_style_bg_color(obj, LV_PART_MAIN);
  dsc.bg_opa = disabled ? {disabled_track_opa} : {track_opa};
  const lv_area_t band = {{area.x1, band_top, area.x2, band_bottom}};
  lv_draw_rect(layer, &dsc, &band);

  dsc.bg_color = lv_obj_get_style_bg_color(obj, LV_PART_INDICATOR);
  /* The disabled fill is the only translucent one (the style carries the
     colour, this table carries the opacity). */
  dsc.bg_opa = disabled ? {disabled_fill_opa} : LV_OPA_COVER;

{fill}

{handle_code}
}}, LV_EVENT_DRAW_POST, nullptr);
lv_obj_add_event_cb({var}, [](lv_event_t * e) {{
  /* The paint follows the value, not the indicator LVGL resizes. */
  lv_obj_invalidate(static_cast<lv_obj_t *>(lv_event_get_current_target(e)));
}}, LV_EVENT_VALUE_CHANGED, nullptr);"""


class Md3SliderType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_SLIDER,
            slider_spec.w_type,
            (CONF_MAIN, CONF_INDICATOR, CONF_KNOB),
            MD3_SLIDER_SCHEMA,
            lv_name="slider",
            modify_schema=slider_spec.modify_schema,
        )

    def get_uses(self) -> tuple:
        return ("slider", "bar")

    async def to_code(self, w, config: dict) -> None:
        await slider_spec.to_code(w, config)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        size = config[CONF_SIZE]
        shape = config[CONF_SHAPE]
        handle = config[CONF_HANDLE]
        geometry = metrics(size, shape, handle, config[CONF_HANDLE_SIZE])
        # A slider whose whole value is a state colour (a light's brightness)
        # fills in the same colour as its track; unset is the theme primary.
        active = resolve(tokens, config[CONF_ACTIVE_COLOR])
        track = (
            resolve(tokens, config[CONF_TRACK_COLOR])
            if config.get(CONF_TRACK_COLOR)
            else active
        )
        # The knob is a cut-out for a notch and the handle itself for a dot.
        knob_colour_conf = config.get(CONF_NOTCH_COLOR) or (
            config[CONF_ACTIVE_COLOR] if handle == DOT else "surface"
        )
        notch = resolve(tokens, knob_colour_conf)
        # Styles are shared by name, so every property baked into one has to be
        # in its name: the two colours, the emptiness of the track, and the
        # shape of the handle (which decides the size of the object).
        colour_suffix = (
            f"{style_name(config[CONF_ACTIVE_COLOR])}"
            f"_{style_name(config.get(CONF_TRACK_COLOR) or config[CONF_ACTIVE_COLOR])}"
            f"_{round(config[CONF_TRACK_OPACITY] * 100)}"
        )
        variant = f"{shape}_{size}_{handle}"
        if handle == DOT:
            variant += str(geometry["handle_size"])
        add_lv_use("slider", "bar")
        strip_theme(var)
        disable_default_theme(var)

        # A thin bar is a small target: the touch margin is the line's, not the
        # drawing's, so it reaches a control's height without moving the paint.
        config.setdefault(
            CONF_EXT_CLICK_AREA, max(0, (TOUCH_TARGET - geometry["height"]) // 2)
        )

        # The track: a colour and the object's size. It is painted by the
        # handler below, never by LVGL, so its opacity is baked there and this
        # style keeps the object's background empty.
        add_style(
            var,
            await style(
                f"md3_slider_{variant}_track_{colour_suffix}",
                {
                    "width": "lv_pct(100)",
                    "height": geometry["height"],
                    "radius": geometry["radius"],
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_all": 0,
                    "bg_color": track,
                    "bg_opa": 0.0,
                    "anim_duration": TimePeriodMilliseconds(
                        milliseconds=motion.STATE_DURATION
                    ),
                },
            ).get_var(),
        )

        # The fill and the handle carry a colour only: the paint reads them and
        # a user style can still replace the colour of either.
        add_style(
            var,
            await style(
                f"md3_slider_{variant}_fill_{colour_suffix}",
                {"bg_color": active, "bg_opa": 0.0, "pad_all": 0},
            ).get_var(),
            "LV_PART_INDICATOR",
        )
        add_style(
            var,
            await style(
                f"md3_slider_{variant}_knob_{style_name(knob_colour_conf)}",
                {"bg_color": notch, "bg_opa": 0.0, "pad_all": 0},
            ).get_var(),
            "LV_PART_KNOB",
        )

        # Disabled: dimmed on-surface track and fill, handle unchanged.
        add_style(
            var,
            await style(
                f"md3_slider_{variant}_track_disabled",
                {
                    "bg_color": tokens[CONF_ON_SURFACE],
                    "bg_opa": 0.0,
                },
            ).get_var(),
            "LV_STATE_DISABLED",
        )
        add_style(
            var,
            await style(
                f"md3_slider_{variant}_fill_disabled",
                {"bg_color": tokens[CONF_ON_SURFACE], "bg_opa": 0.0},
            ).get_var(),
            "LV_PART_INDICATOR | LV_STATE_DISABLED",
        )

        if focus_enabled(tokens):
            ring = focus_ring(active)
            for state in ("FOCUSED", "FOCUS_KEY"):
                add_style(
                    var,
                    await style(
                        f"md3_slider_{variant}_focus_{colour_suffix}", ring
                    ).get_var(),
                    f"LV_STATE_{state}",
                )

        cg.add(
            RawStatement(
                paint(
                    var,
                    geometry,
                    handle,
                    round(config[CONF_TRACK_OPACITY] * 255),
                    round(DISABLED_TRACK_OPACITY * 255),
                    round(DISABLED_FILL_OPACITY * 255),
                )
            )
        )


md3_slider_spec = Md3SliderType()
