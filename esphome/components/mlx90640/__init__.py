import esphome.codegen as cg
from esphome.components import camera_encoder, i2c
from esphome.components.const import CONF_SCALE
import esphome.config_validation as cv
from esphome.const import CONF_ID
from esphome.core import CORE
from esphome.core.entity_helpers import setup_entity
import esphome.final_validate as fv
from esphome.types import ConfigType

CODEOWNERS = ["@m5stack"]
DEPENDENCIES = ["i2c"]
DOMAIN = "mlx90640"
MULTI_CONF = True

CONF_CAMERA = "camera"
CONF_EMISSIVITY = "emissivity"
CONF_IDLE_FRAMERATE = "idle_framerate"
CONF_MLX90640_ID = "mlx90640_id"
CONF_REFRESH_RATE = "refresh_rate"


def AUTO_LOAD(config: list[ConfigType] | None = None) -> list[str]:
    if config is not None and any(CONF_CAMERA in conf for conf in config):
        return ["camera", "camera_encoder"]
    return []


mlx90640_ns = cg.esphome_ns.namespace("mlx90640")
MLX90640Component = mlx90640_ns.class_(
    "MLX90640Component", cg.PollingComponent, i2c.I2CDevice
)
MLX90640Camera = mlx90640_ns.class_("MLX90640Camera", cg.Component, cg.EntityBase)

RefreshRate = mlx90640_ns.enum("RefreshRate", is_class=True)
REFRESH_RATES = {
    0.5: RefreshRate.REFRESH_RATE_0_5HZ,
    1: RefreshRate.REFRESH_RATE_1HZ,
    2: RefreshRate.REFRESH_RATE_2HZ,
    4: RefreshRate.REFRESH_RATE_4HZ,
    8: RefreshRate.REFRESH_RATE_8HZ,
}


def validate_refresh_rate(value: object) -> float:
    value = cv.frequency(value)
    if value not in REFRESH_RATES:
        raise cv.Invalid(
            f"The refresh rate must be one of {', '.join(f'{rate:g}Hz' for rate in REFRESH_RATES)}"
        )
    return value


CAMERA_SCHEMA = cv.ENTITY_BASE_SCHEMA.extend(
    {
        cv.GenerateID(): cv.declare_id(MLX90640Camera),
        # The sensor is 32 x 24 pixels; the image is enlarged by this factor.
        cv.Optional(CONF_SCALE, default=4): cv.int_range(min=1, max=10),
        # Images sent without a request, as esp32_camera does; Home Assistant shows the camera once it has one.
        cv.Optional(CONF_IDLE_FRAMERATE, default="0.1 fps"): cv.All(
            cv.framerate, cv.Range(min=0, max=1)
        ),
    }
).extend(cv.COMPONENT_SCHEMA)

CONFIG_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(MLX90640Component),
            cv.Optional(CONF_REFRESH_RATE, default="2Hz"): validate_refresh_rate,
            cv.Optional(CONF_EMISSIVITY, default=0.95): cv.float_range(
                min=0.1, max=1.0
            ),
            cv.Optional(CONF_CAMERA): cv.All(CAMERA_SCHEMA, cv.only_on_esp32),
        }
    )
    .extend(cv.polling_component_schema("10s"))
    .extend(i2c.i2c_device_schema(0x33))
)


def _final_validate(config: ConfigType) -> ConfigType:
    # A subpage must be read before the sensor overwrites it with the next one. Pieces are read until 10 ms have passed
    # in a loop, so at 50 kHz one piece of about 12 ms goes per loop and a subpage takes about 420 ms. Reading may
    # start up to a quarter of a subpage late, so each 1 Hz of refresh rate needs 50 kHz of bus speed.
    rate = config[CONF_REFRESH_RATE]
    min_frequency = f"{rate * 50:g}kHz"
    try:
        i2c.final_validate_device_schema(DOMAIN, min_frequency=min_frequency)(config)
    except cv.Invalid as err:
        raise cv.Invalid(
            f"At a refresh rate of {rate:g}Hz the I2C bus must run at {min_frequency} or faster; "
            f"set 'frequency: 400kHz' on the i2c bus or lower the refresh rate",
            path=[CONF_REFRESH_RATE],
        ) from err
    if CONF_CAMERA not in config:
        return config
    full_config = fv.full_config.get()
    cameras = sum(CONF_CAMERA in conf for conf in full_config[DOMAIN])
    if cameras > 1 or "esp32_camera" in full_config:
        raise cv.Invalid("Only one camera is supported per device")
    return config


FINAL_VALIDATE_SCHEMA = _final_validate


async def to_code(config: ConfigType) -> None:
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await i2c.register_i2c_device(var, config)
    cg.add(var.set_refresh_rate(REFRESH_RATES[config[CONF_REFRESH_RATE]]))
    cg.add(var.set_emissivity(config[CONF_EMISSIVITY]))

    if (camera := config.get(CONF_CAMERA)) is not None:
        cg.add_define("USE_CAMERA")
        cg.add_define("USE_MLX90640_CAMERA")
        # camera_encoder is loaded with the camera, so its JPEG settings stay configurable there.
        encoder = await cg.get_variable(CORE.config[camera_encoder.DOMAIN][CONF_ID])
        idle_framerate = camera[CONF_IDLE_FRAMERATE]
        idle_interval = 0 if idle_framerate == 0 else round(1000 / idle_framerate)
        cam = cg.new_Pvariable(
            camera[CONF_ID], var, encoder, camera[CONF_SCALE], idle_interval
        )
        await setup_entity(cam, camera, "camera")
        await cg.register_component(cam, camera)
