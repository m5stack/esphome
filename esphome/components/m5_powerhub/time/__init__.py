from esphome import automation
import esphome.codegen as cg
from esphome.components import time
import esphome.config_validation as cv
from esphome.const import CONF_ID

from .. import BASE_SCHEMA, CONF_M5_POWERHUB_ID, m5_powerhub_ns

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["m5_powerhub"]


PowerHubTime = m5_powerhub_ns.class_("PowerHubTime", time.RealTimeClock)

CONFIG_SCHEMA = time.TIME_SCHEMA.extend(
    {cv.GenerateID(): cv.declare_id(PowerHubTime)}
).extend(BASE_SCHEMA)
for method in ("read_time", "write_time"):
    automation.register_apply_action(
        f"m5_powerhub.{method}",
        automation.maybe_simple_id({cv.GenerateID(): cv.use_id(PowerHubTime)}),
        automation.ApplyCall(f"{method}()"),
    )


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await time.register_time(var, config)
    await cg.register_parented(var, config[CONF_M5_POWERHUB_ID])
