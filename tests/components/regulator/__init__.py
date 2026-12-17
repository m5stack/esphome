import esphome.codegen as cg
from esphome.types import ConfigType
from tests.testing_helpers import ComponentManifestOverride


def override_manifest(manifest: ComponentManifestOverride) -> None:
    """Give the test binary the registry size it needs.

    `REGULATOR_COUNT` normally comes from the platform components' slot
    requests. The C++ tests build regulators by hand, so they supply the count.
    """

    async def to_code_testing(config: ConfigType) -> None:
        cg.add_define("REGULATOR_COUNT", 32)

    manifest.to_code = to_code_testing
