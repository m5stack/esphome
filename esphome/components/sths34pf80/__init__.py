import esphome.codegen as cg
from esphome.components import i2c

DEPENDENCIES = ["i2c"]
CODEOWNERS = ["@m5stack"]
DOMAIN = "sths34pf80"

sths34pf80_ns = cg.esphome_ns.namespace("sths34pf80")
STHS34PF80Component = sths34pf80_ns.class_(
    "STHS34PF80Component", cg.PollingComponent, i2c.I2CDevice
)
