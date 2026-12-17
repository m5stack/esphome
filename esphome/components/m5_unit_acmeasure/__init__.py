import esphome.codegen as cg
from esphome.components import i2c

CODEOWNERS = ["@Jasionf"]
DEPENDENCIES = ["i2c"]
DOMAIN = "m5_unit_acmeasure"

unit_acmeasure_ns = cg.esphome_ns.namespace("m5_unit_acmeasure")
UnitACMeasureComponent = unit_acmeasure_ns.class_(
    "UnitACMeasureComponent",
    cg.PollingComponent,
    i2c.I2CDevice,
)

# Expose CONFIG_SCHEMA and to_code so this component can be used
# directly as a top-level YAML block (unit_acmeasure:).
__all__ = ["CONFIG_SCHEMA", "to_code"]

from .sensor import CONFIG_SCHEMA, to_code  # noqa: E402  # pylint: disable=wrong-import-position
