# Regulator: implementation status

A regulator is an independent power resource. The hardware that produces it is
an implementation detail: a GPIO load switch, a standalone DC-DC converter and
one rail inside a PMIC are all regulators. A PMIC can provide several
regulators, but it is not itself a regulator.

Phase 1 implements the provider layer. Consumers (displays, sensors, audio
codecs, ...) that ask for a regulator by ID are phase 2.

## Phase 1 scope

| Item | Implementation | Status |
| --- | --- | --- |
| Abstract `regulator` platform | `Regulator` base class, `RegulatorCore` registry | Done |
| GPIO provider | `platform: gpio`, `GPIORegulator` | Done |
| PMIC provider | `platform: axp2101`, `AXP2101Regulator` | Done |
| Startup voltage | `voltage:` applied before the rail is switched on | Done |
| Boot state | `boot_on:` switches the regulator on in `setup()` | Done |
| Always-on protection | `always_on:` implies `boot_on:` and refuses `disable()` | Done |
| Startup delay | `startup_delay:` waits after switching on | Done |
| Voltage range constraints | Hardware window from the provider, optionally narrowed by `min_voltage:`/`max_voltage:` | Done |
| Rail ownership | A rail can be claimed by only one switch, output or regulator | Done |
| Registration | Every provider registers with `RegulatorCore`, addressable by its YAML ID | Done |

## Configuration

```yaml
regulator:
  - platform: gpio
    pin: GPIO10
    id: load_switch
    boot_on: true
    always_on: true
    startup_delay: 10ms

  - platform: axp2101
    axp_id: pmu
    voltage: 3300mV          # default for the rails below
    rails:
      - id: rail_dcdc1
        rail: DCDC1
        voltage: 3300mV
        boot_on: true
      - id: rail_aldo1
        rail: ALDO1
        voltage: 1800mV
        always_on: true
        startup_delay: 5ms
```

Options written on an AXP2101 entry are defaults for all of its rails. A rail
that sets the same option overrides the entry value.

## Design decisions

- **`always_on` implies `boot_on`.** A regulator that cannot be switched off has
  to be on after boot as well. The schema fills `boot_on:` in so the generated
  code and the log show the effective state.
- **A GPIO regulator without `boot_on` starts off.** The pin is driven inactive
  in `setup()`, so the load does not depend on the level the pin held through
  reset. A PMIC rail without `boot_on` is left at the state the chip comes up in,
  because that state is often needed by the MCU itself.
- **The startup voltage is written before the rail is enabled.** A rail never
  comes up at a stale set point.
- **Always-on protection is in the base class.** Platforms cannot forget it:
  `disable()` refuses and logs a warning.
- **The AXP2101 model table owns the exact voltage windows.** Python checks the
  configuration shape and the broad range; the provider checks the per-rail
  window and the exact step. A voltage between two steps fails setup instead of
  being silently rounded.
- **One rail, one owner.** `final_validate_rail_claims()` now scans
  `regulator:` entries too, so a switch, an output and a regulator cannot fight
  over the same AXP rail.
- **No generic `PMICRegulator` class yet.** With one PMIC implementation it would
  only be a base class with no shared code. `AXP2101Regulator` is the concrete
  PMIC provider; a shared base can be extracted when a second PMIC arrives.
- **Code generation uses only helpers that exist in the released core.** The
  component is used as an `external_components` entry against ESPHome 2026.10,
  so `register_regulator()` sets `min_voltage`/`max_voltage` with explicit
  `is not None` checks instead of `cg.add_optional`, and the GPIO provider uses
  `cg.gpio_pin_expression()` instead of the newer `cg.add_pin()`.
- **Setup priority.** The base runs at `HARDWARE`, after the PMIC hub (IO) and
  buses. A GPIO regulator on an MCU pin that is switched on at boot runs at
  `POWER`; a pin behind an expander waits for the expander at `IO`.

## Phase 2: consumers

Not part of this change.

| Item | Notes |
| --- | --- |
| Consumer API | Components reference a regulator by ID and request enable/voltage. |
| Shared rails | Several consumers may share one regulator; reference counting keeps it on while any consumer needs it. |
| Voltage arbitration | Consumers may request different voltages; the provider must resolve them (highest request, range intersection, or explicit policy). |
| Actions and conditions | `regulator.turn_on`, `regulator.turn_off`, `regulator.set_voltage`, and a condition for enabled state. |
| Autoconfiguration | Let display, audio and sensor platforms accept a regulator reference without each one writing its own enable sequence. |

## Possible additional providers

| Provider | Notes |
| --- | --- |
| `esp_ldo` | The ESP32-P4 internal LDO already has channel and voltage handling; it can become a provider. |
| Generic PWM/feedback DC-DC | A converter controlled by a PWM duty cycle, with a voltage table from the configuration. |
| AXP192 | Reuse the AXP base tables and this regulator platform once the AXP192 model table exists. |

## Tests

| Item | Command | Result |
| --- | --- | --- |
| Base class and registry | `script/cpp_unit_test.py regulator` | 13 passed |
| GPIO provider | `script/cpp_unit_test.py gpio` | 8 passed |
| AXP2101 provider | `script/cpp_unit_test.py axp2101` | 94 passed |
| Python schema tests | `pytest tests/unit_tests/components/test_regulator.py tests/unit_tests/components/test_axp2101_rails.py` | 43 passed |
| GPIO YAML compile | `script/test_build_components -e compile -c regulator -t esp32-idf` | passed |
| AXP2101 YAML compile | `script/test_build_components -e compile -c axp2101 -t esp32-idf` | passed |
| Formatting and lint | `clang-format`, `ruff`, `script/ci-custom.py` | passed |
