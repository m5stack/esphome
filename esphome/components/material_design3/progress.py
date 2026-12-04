"""`md3_progress` — a Material 3 linear progress indicator.

    - md3_progress:
        id: upload
        value: 64
        max_value: 100
        on_value: [...]

The widget *is* an LVGL bar, so `value`, `min_value`, `max_value`, `mode`,
`start_value`, `animated` and the update actions all work as they do for
`bar:`. The M3 skin is the 4dp rounded track: surface-container-highest with a
primary indicator.

M3's indeterminate linear indicator is an animation that LVGL's bar has no mode
for; use `md3_loading_indicator` (the circular indeterminate indicator) where a
loading state is needed.
"""

from esphome.const import CONF_VALUE
from esphome.cpp_generator import RawStatement

from ..lvgl.defines import CONF_ANIMATED, CONF_INDICATOR, CONF_MAIN, add_lv_use
from ..lvgl.lv_validation import lv_int
from ..lvgl.lvcode import lv_add
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.lv_bar import bar_spec
from . import CONF_PRIMARY, CONF_SURFACE_CONTAINER_HIGHEST, get_tokens, motion
from .helpers import add_style, disable_default_theme, strip_theme, style

CONF_MD3_PROGRESS = "md3_progress"

TRACK_HEIGHT = 4
RADIUS = 2

MD3_PROGRESS_SCHEMA = bar_spec.schema


class Md3ProgressType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_PROGRESS,
            bar_spec.w_type,
            (CONF_MAIN, CONF_INDICATOR),
            MD3_PROGRESS_SCHEMA,
            lv_name="bar",
            modify_schema=bar_spec.modify_schema,
        )

    async def to_code(self, w, config: dict) -> None:
        bar_conf = dict(config)
        bar_conf[CONF_ANIMATED] = False
        value = bar_conf.pop(CONF_VALUE, None)
        await bar_spec.to_code(w, bar_conf)
        if value is not None:
            value = await lv_int.process(value)
            lv_add(
                RawStatement(
                    f"material_design3::motion::animate_bar({w.obj}, {value}, "
                    f"{motion.PROGRESS_DURATION}, "
                    f"{motion.curve(motion.EMPHASIZED_DECELERATE)});"
                )
            )

    def get_uses(self) -> tuple:
        return ("bar",)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        motion.ensure_motion()
        add_lv_use("bar")
        strip_theme(var)
        disable_default_theme(var)
        add_style(
            var,
            await style(
                "md3_progress_track",
                {
                    "width": "lv_pct(100)",
                    "height": TRACK_HEIGHT,
                    "radius": RADIUS,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_all": 0,
                    "bg_color": tokens[CONF_SURFACE_CONTAINER_HIGHEST],
                    "bg_opa": 1.0,
                },
            ).get_var(),
        )
        add_style(
            var,
            await style(
                "md3_progress_indicator",
                {
                    "radius": RADIUS,
                    "bg_color": tokens[CONF_PRIMARY],
                    "bg_opa": 1.0,
                },
            ).get_var(),
            "LV_PART_INDICATOR",
        )


md3_progress_spec = Md3ProgressType()
