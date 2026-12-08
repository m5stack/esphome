import esphome.codegen as cg
from esphome.types import ConfigType
from tests.testing_helpers import ComponentManifestOverride


def override_manifest(manifest: ComponentManifestOverride) -> None:
    # The harness gives a multi-instance component an empty list and never calls its to_code,
    # so take a single empty config instead and compile in the camera; the tests use a fake encoder.
    async def to_code_testing(config: ConfigType) -> None:
        cg.add_define("USE_MLX90640_CAMERA")

    manifest.multi_conf = False
    manifest.to_code = to_code_testing
    manifest.dependencies = [*manifest.dependencies, "camera"]
