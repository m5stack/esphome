# AXP192

ESPHome component for the X-Powers AXP192 power management IC, used on boards
such as the M5Stack Core2 and M5StickC.

> [!NOTE]
> This component was rewritten from the datasheet (X-Powers AXP192 V1.2). The
> earlier version was derived from the AXP2101 driver and addressed registers the
> AXP192 does not have, so its configuration keys have changed. The last section
> lists what moved.

## The chip

| Block | What the AXP192 provides |
| --- | --- |
| Converters | DCDC1 (0.7–3.5 V, 1.2 A), DCDC2 (0.7–2.275 V, 1.6 A), DCDC3 (0.7–3.5 V, 0.7 A) |
| LDOs | LDO1 (RTC, fixed, always on), LDO2 and LDO3 (1.8–3.3 V, 200 mA), LDOIO0 (1.8–3.3 V, 50 mA on GPIO0) |
| Switch | EXTEN, a switched path to an external regulator |
| Charger | Cell charging with JEITA temperature windows, backup battery charging |
| Measurements | 15 ADC channels, a 24 bit battery power value and two 32 bit coulomb counters |
| Interrupts | 29 sources across four status registers, on a single active low IRQ line |
| GPIO | GPIO0–GPIO4, each with several functions |

The AXP192 has **no chip ID register**, so the component cannot verify which chip
answered. It only checks that the bus responds during setup.

There is also **no register that restarts the SoC**, unlike the AXP2101, so there
is no `restart` button or action.

## Configuration

```yaml
i2c:
  sda: GPIO21
  scl: GPIO22

axp192:
  id: pmu
  # Optional: let the component know about interrupts instead of polling them.
  irq_pin: GPIO35
  # Only used without `irq_pin`: how often the interrupt status registers are
  # read. `never` leaves them alone.
  event_poll_interval: 100ms
  # How often the status registers are refreshed and the entities published.
  update_interval: 60s
```

Entity platforms attach to the hub through `axp_id:`, which may be omitted when
the configuration has a single AXP192.

### sensor

Every key is optional. Values are read once per hub `update_interval`.

| Key | Unit |
| --- | --- |
| `battery_voltage` | V |
| `battery_level` | % |
| `battery_charge_current` | A |
| `battery_discharge_current` | A |
| `battery_power` | W |
| `acin_voltage`, `acin_current` | V, A |
| `vbus_voltage`, `vbus_current` | V, A |
| `aps_voltage` | V |
| `ts_voltage` | V |
| `die_temperature` | °C |

The AXP192 has no state of charge register. `battery_level` is an estimate
derived from the battery voltage and charge current, using the same curve as
M5Unified's AXP192 driver. The component reports nothing while no battery is
present, and clamps the result to 0–100%.

`gpio0_voltage` to `gpio3_voltage` exist in the model table and can be read
through the hub API, but they are not offered as sensors, because measuring one
means switching that pin to the ADC function, which the `pin:` platform owns.

### binary_sensor

| Key | Register |
| --- | --- |
| `acin_present`, `acin_good` | REG 00H b7, b6 |
| `vbus_present`, `vbus_good`, `vbus_above_vhold` | REG 00H b5, b4, b3 |
| `battery_charging` | REG 01H b6 |
| `battery_discharging` | REG 00H b2 = 0 |
| `battery_present`, `battery_active_mode` | REG 01H b5, b3 |
| `over_temperature`, `charge_current_limited` | REG 01H b7, b2 |
| `acin_vbus_shorted`, `boot_from_acin_vbus` | REG 00H b1, b0 |
| `power_on_mode_b` | REG 01H b1 |

### switch

A `switch:` entry is either one rail or a group of the chip's on/off settings.

```yaml
switch:
  - platform: axp192
    rail: LDO2
    name: LCD Power
  - platform: axp192
    charging:
      name: Charging
    gauge:
      name: Coulomb Counter
      restore_mode: RESTORE_DEFAULT_ON
```

Rails: `DCDC1`, `DCDC2`, `DCDC3`, `LDO2`, `LDO3`, `LDOIO0`, `EXTEN`.
Settings: `charging`, `gauge`, `battery_monitor`, `over_temperature_shutdown`,
`vbus_vhold_enable`, `vbus_ignore_n_vbusen`, `backup_battery_charging`,
`charge_external_channel`, `dcdc1_force_pwm`, `dcdc2_force_pwm`,
`dcdc3_force_pwm`.

The settings default to `restore_mode: DISABLED`, which reads the chip and reports
what it finds instead of writing a state nobody asked for.

A rail may only be driven by one entity: a second `switch`, `output` or
`regulator` on the same rail is rejected during validation.

### output

Drives a rail from a 0..1 level, which makes it usable with
`platform: monochromatic` for backlight dimming. A level of 0 switches the rail
off.

```yaml
output:
  - platform: axp192
    rail: DCDC3
    id: backlight_voltage
    min_voltage: 2100
    max_voltage: 3300
```

### select

| Key | Options |
| --- | --- |
| `charge_current` | 100 … 1320 mA, 16 steps |
| `charge_voltage` | 4.1 V, 4.15 V, 4.2 V, 4.36 V |
| `charge_termination_current` | 10 %, 15 % |
| `vbus_current_limit` | `none`, 500 mA, 100 mA |
| `vbus_vhold` | 4.0 … 4.7 V |
| `precharge_timeout` | 30, 40, 50, 60 min |
| `constant_current_timeout` | 7, 8, 9, 10 h |
| `power_key_on_time` | 128 ms, 512 ms, 1 s, 2 s |
| `power_key_long_press` | 1, 1.5, 2, 2.5 s |
| `power_key_off_time` | 4, 6, 8, 10 s |
| `backup_battery_voltage` | 3.1 V, 3.0 V, 2.5 V |
| `backup_battery_current` | 50, 100, 200, 400 µA |
| `vbus_valid_voltage` | 4.0 V, 4.15 V, 4.45 V, 4.55 V |

`backup_battery_voltage` leaves out the datasheet's second code for 3.0 V, so the
setting never shows two identical options.

### number

| Key | Range | Unit |
| --- | --- | --- |
| `voff_voltage` | 2600–3300 | mV |
| `gpio1_adc_irq_rise` | 0–2040 | mV |
| `gpio1_adc_irq_fall` | 0–2040 | mV |
| `timer_minutes` | 0–127 (0 leaves the timer off) | min |

### button and actions

`shutdown` (REG 32H b7) and `reset_gauge` (REG B8H b5) are available both as
button keys and as the actions `axp192.shutdown` and `axp192.reset_gauge`.

### event

One entity reports the interrupt sources it subscribes to; `events:` narrows the
default list of all 29.

```yaml
event:
  - platform: axp192
    name: PMU Event
    events: [power_key_short_press, power_key_long_press]
    device_class: button
```

REG 4DH (IRQ5) is not modelled: it holds the internal timer timeout and the
GPIO0–GPIO2 edge detectors, and it does not sit next to the four status registers
the hub reads in one go.

### regulator

```yaml
regulator:
  - platform: axp192
    voltage: 3300mV
    rails:
      - id: rail_ldo3
        rail: LDO3
        boot_on: true
```

### GPIO expander

GPIO0 to GPIO4 are offered as `pin:` providers, so any ESPHome entity that takes
a pin can use them:

```yaml
switch:
  - platform: gpio
    name: Speaker Enable
    pin:
      axp192: pmu
      number: 3
      mode: output

binary_sensor:
  - platform: gpio
    name: Docked
    pin:
      axp192: pmu
      number: 4
      mode: input
      pulldown: true
```

Four things are worth knowing:

* **Outputs are NMOS open drain only.** There is no push-pull mode, so an output
  either pulls the pin low or releases it; an external pull-up provides the high
  level. That is why the pin schema accepts `output: true` and has no
  `open_drain` option.
* **`inverted: true` is often what an application wants**, because "on" usually
  means pulling the pin low rather than releasing it.
* **GPIO0 shares its pin with LDOIO0.** Driving GPIO0 as a digital output and
  configuring the `LDOIO0` rail both write REG 90H's function field, so only one
  of the two can be in use.
* **`pulldown: true`** is available on GPIO0 to GPIO2 only; GPIO3 and GPIO4 have
  no pull-down of their own.

GPIO5 is not offered. It shares the N_RSTO pin, which resets the application
processor on boards that wire it up.

## Changes from the previous version

| Old | New |
| --- | --- |
| `axp192_id:` on entities | `axp_id:` |
| One `sensor:` entry with `battery_level`, `usb_voltage`, `usb_current`, `internal_temperature`, `battery_connected`, `battery_in_active_mode`, `over_temperature`, `low_charge_current` | Separate `sensor:` and `binary_sensor:` platforms; `usb_*` is now `vbus_*`; `internal_temperature` is `die_temperature` |
| `output:` with `channel: ALDO1` … `DLDO3` | `rail:` with `DCDC1`–`DCDC3`, `LDO2`, `LDO3`, `LDOIO0`, `EXTEN` |
| `switch:` with `led_pwr` / `vibration_motor` | `rail:` switches, or `pin:` GPIOs on the expander |
| Battery percentage estimated from voltage and current with calibration keys | `battery_level` uses the fixed M5Unified voltage and charge-current estimate; the calibration keys are removed |

The AXP192 has no ALDO or DLDO outputs at all; those rails belong to the AXP2101.
On board definitions copied from AXP2101 examples, `ALDO3` maps to `LDO3` and
`DLDO2` to `LDO2` after checking the schematic.
