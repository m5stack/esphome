# M5Stack PowerHub

The STM32 uses I²C address 0x50. The hub checks the address register at startup.
Configure the board's I²C bus separately. The default polling interval is 10 seconds.

```yaml
m5_powerhub:
  id: hub

sensor:
  - platform: m5_powerhub
    m5_powerhub_id: hub
    battery_voltage:
      name: Battery Voltage
    battery_current:
      name: Battery Current

switch:
  - platform: m5_powerhub
    channel: VAMETER
    name: Meter Power
    restore_mode: ALWAYS_ON
```

## Migration from powerhub

Use m5_powerhub for the hub, platforms and RTC action prefix. Replace powerhub_id
with m5_powerhub_id. Set update_interval on the hub. Replace the
RS485_CAN_DIRECTION switch with select.rs485_can_direction. Input and Output
map to register 0x24 values 0 and 1. Selecting Output immediately energizes
the ports. Configure the voltage and limit first.

Each change reads and writes the five consecutive registers 0x20–0x24,
then publishes the values read back. Selecting Input clears the output enable
at 0x23. Selecting Output sets it. If the direction is Output with the output
disabled, select Input before adjusting voltage or current to avoid reactivation.

- Meter channels are battery, can, rs485, usb, grove_red and grove_blue with
  suffixes _voltage (mV) and _current (signed mA). Enable VAMETER for measurements.
  The protocol does not define a battery_level conversion.
- The button binary sensor samples bit 0 every 20 ms. Move charge_status from text_sensor
  to binary_sensor (battery_charging). Register 0x50 reports idle (0), charging
  (1) or error (2). Errors and reserved values invalidate the state. vin_status reports input presence.
- Power switches use LED, USB, GROVE_RED, GROVE_BLUE, RS485_CAN, VAMETER and CHARGE.
  The usb_mode select offers Default, Host for USB-A and Host for USB-C in register order.
- The rs485_can_output_voltage number uses 3000–20000 mV in 20 mV steps.
  rs485_can_current_limit requests 13–3304 mA. The driver rounds down to a
  hardware step, caps output at 20 W and reads back both settings.
- RGB channels are USB_C, USB_A, GROVE_BLUE, RS485_CAN, GROVE_RED, CHARGE,
  POWER_LEFT and POWER_RIGHT. Enable LED power before driving them.
- The time platform stores UTC. Use m5_powerhub.read_time on boot and
  m5_powerhub.write_time after network synchronization.

Register references are PowerHub Register Table V2 and STM32 Protocol V1.0.
The color and brightness illustrations are swapped in the protocol. The
register table assigns BGR to 0x60–0x7F and brightness to 0x80–0x87.
The RTC accepts both Sunday masks and uses the table's two-digit year.

## Battery percentage

The battery_level sensor reports a battery percentage. By default it follows
M5Unified's PowerHub conversion, using half the pack voltage and mapping
3300–4100 mV per cell to 0–100%, truncated and clamped. Setting either
capacity_mah or resistance_mohm enables the filtered 2S profile instead. It shares the raw meter sample, independent of voltage and current filters.
Set capacity_mah to the installed pack capacity to enable trapezoidal coulomb
counting with slow voltage correction. Positive current means discharge.
Set resistance_mohm only after measuring pack resistance. Both settings default
to zero. Use a poll interval below 30 seconds. Gaps over 30 seconds, large voltage
steps and invalid samples reset the estimate. No state persists across a reboot.
Voltage alone cannot reliably distinguish an empty battery slot from charger bias.
