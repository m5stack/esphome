"""`md3_circular_progress` — a Material 3 determinate circular progress ring.

    - md3_circular_progress:
        id: storage
        value: 64
        size: medium             # small 24 / medium 40 / large 56

An LVGL arc with a four-dp stroke: surface-container-highest full-circle track
and a primary indicator that starts at 12 o'clock. The indeterminate ring is
`md3_loading_indicator`; this widget is the determinate counterpart.

`min_value` / `max_value` default to 0/100 and `value` can be changed at run
time with `lvgl.md3_circular_progress.update: {id: storage, value: 80}`.
"""

import esphome.config_validation as cv
from esphome.const import CONF_MAX_VALUE, CONF_MIN_VALUE, CONF_SIZE, CONF_VALUE
from esphome.cpp_generator import RawStatement
from esphome.cpp_types import nullptr

from ..lvgl.defines import CONF_INDICATOR, CONF_KNOB, CONF_MAIN, add_lv_use, literal
from ..lvgl.lv_validation import lv_int
from ..lvgl.lvcode import lv, lv_add
from ..lvgl.widgets import WidgetType
from ..lvgl.widgets.arc import arc_spec
from . import CONF_PRIMARY, CONF_SURFACE_CONTAINER_HIGHEST, get_tokens, motion
from .helpers import add_style, disable_default_theme, strip_theme, style

CONF_MD3_CIRCULAR_PROGRESS = "md3_circular_progress"

SMALL = "small"
MEDIUM = "medium"
LARGE = "large"

# size -> (diameter, stroke)
METRICS = {SMALL: (24, 3), MEDIUM: (40, 4), LARGE: (56, 4)}

# (min_value, max_value, value) is what an update action may change.
MD3_CIRCULAR_PROGRESS_MODIFY_SCHEMA = cv.Schema(
    {
        cv.Optional(CONF_VALUE): lv_int,
        cv.Optional(CONF_MIN_VALUE): lv_int,
        cv.Optional(CONF_MAX_VALUE): lv_int,
    }
)

MD3_CIRCULAR_PROGRESS_SCHEMA = MD3_CIRCULAR_PROGRESS_MODIFY_SCHEMA.extend(
    {
        cv.Optional(CONF_SIZE, default=MEDIUM): cv.one_of(
            SMALL, MEDIUM, LARGE, lower=True
        ),
    }
)


class Md3CircularProgressType(WidgetType):
    def __init__(self) -> None:
        super().__init__(
            CONF_MD3_CIRCULAR_PROGRESS,
            arc_spec.w_type,
            (CONF_MAIN, CONF_INDICATOR, CONF_KNOB),
            MD3_CIRCULAR_PROGRESS_SCHEMA,
            lv_name="arc",
            modify_schema=MD3_CIRCULAR_PROGRESS_MODIFY_SCHEMA,
        )

    def get_uses(self) -> tuple:
        return ("arc",)

    async def on_create(self, var, config: dict) -> None:
        tokens = get_tokens()
        motion.ensure_motion()
        diameter, stroke = METRICS[config[CONF_SIZE]]
        add_lv_use("arc")
        strip_theme(var)
        disable_default_theme(var)
        add_style(
            var,
            await style(
                f"md3_circular_progress_{config[CONF_SIZE]}",
                {
                    "width": diameter,
                    "height": diameter,
                    "radius": diameter // 2,
                    "border_width": 0,
                    "shadow_width": 0,
                    "pad_all": 0,
                    "bg_opa": 0.0,
                    "arc_width": stroke,
                    "arc_color": tokens[CONF_SURFACE_CONTAINER_HIGHEST],
                    "arc_opa": 1.0,
                    "arc_rounded": True,
                },
            ).get_var(),
        )
        add_style(
            var,
            await style(
                f"md3_circular_progress_{config[CONF_SIZE]}_indicator",
                {
                    "arc_width": stroke,
                    "arc_color": tokens[CONF_PRIMARY],
                    "arc_opa": 1.0,
                    "arc_rounded": True,
                },
            ).get_var(),
            "LV_PART_INDICATOR",
        )
        lv.obj_remove_style(var, nullptr, literal("LV_PART_KNOB"))

    async def to_code(self, w, config: dict) -> None:
        if CONF_MIN_VALUE in config or CONF_MAX_VALUE in config:
            lv.arc_set_range(
                w.obj,
                await lv_int.process(config.get(CONF_MIN_VALUE, 0)),
                await lv_int.process(config.get(CONF_MAX_VALUE, 100)),
            )
        # A full ring starting at 12 o'clock. Setting this on every codegen
        # pass is harmless and keeps update actions self-contained.
        lv.arc_set_bg_angles(w.obj, 0, 360)
        lv.arc_set_rotation(w.obj, 270)
        if (value := config.get(CONF_VALUE)) is not None:
            value = await lv_int.process(value)
            lv_add(
                RawStatement(
                    f"material_design3::motion::animate_arc({w.obj}, {value}, "
                    f"{motion.ARC_DURATION}, {motion.curve(motion.EMPHASIZED_DECELERATE)});"
                )
            )


md3_circular_progress_spec = Md3CircularProgressType()
