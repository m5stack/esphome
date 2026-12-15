#pragma once

#include <array>

#include "esphome/core/component.h"
#include "esphome/core/defines.h"
#include "esphome/components/i2c/i2c.h"
#ifdef USE_BINARY_SENSOR
#include "esphome/components/binary_sensor/binary_sensor.h"
#endif

namespace esphome::m5_unit_byte {

// I2C register map of the Unit ByteSwitch and Unit ByteButton, from M5Stack's unit firmware
// (https://github.com/m5stack/M5Unit-ByteSwitch-Internal-FW) and the M5Unit-ByteButton library.
// Colours are uint32_t 0x00RRGGBB, little-endian.
enum : uint8_t {
  REG_STATUS = 0x00,             // one bit per channel
  REG_BRIGHTNESS = 0x10,         // 9x uint8_t, scales every colour of that LED
  REG_LED_MODE = 0x19,           // LedMode
  REG_COLOR = 0x20,              // 9x colour the host sets, shown in LED_MODE_HOST
  REG_AUTOMATIC_COLOR_0 = 0x70,  // 8x colour shown in LED_MODE_AUTOMATIC while the channel's status bit is 0
  REG_AUTOMATIC_COLOR_1 = 0x90,  // 8x colour shown in LED_MODE_AUTOMATIC while the channel's status bit is 1
  REG_FIRMWARE_VERSION = 0xFE,
};

enum LedMode : uint8_t {
  LED_MODE_HOST = 0,
  LED_MODE_AUTOMATIC = 1,
};

static constexpr uint8_t CHANNEL_COUNT = 8;
// One LED by each channel, then the indicator LED
static constexpr uint8_t LED_COUNT = CHANNEL_COUNT + 1;
static constexpr uint8_t INDICATOR_LED = CHANNEL_COUNT;

/// Hub for one M5Stack Unit ByteSwitch or Unit ByteButton: 8 inputs and 9 RGB LEDs behind an STM32.
class M5UnitByte : public i2c::I2CDevice, public Component {
 public:
  /// `active_low` is set for the ByteButton, whose status bit is 0 while a button is pressed.
  explicit M5UnitByte(bool active_low) : active_low_(active_low) {}

  void setup() override;
  void loop() override;
  void dump_config() override;

  /// Let the unit light each channel's LED from the channel's state. Colours are 0xRRGGBB.
  void set_automatic_colors(uint32_t on_color, uint32_t off_color) {
    this->on_color_ = on_color;
    this->off_color_ = off_color;
    this->automatic_leds_ = true;
  }
  /// Some light drives an LED by a channel, so the unit must show the host's colours.
  void set_host_leds() { this->host_leds_ = true; }

#ifdef USE_BINARY_SENSOR
  void set_channel_binary_sensor(uint8_t channel, binary_sensor::BinarySensor *sensor) {
    this->channel_sensors_[channel] = sensor;
  }
#endif

  /// Set an LED's colour; the changes of one loop pass reach the unit in a single write.
  void set_led(uint8_t led, uint8_t red, uint8_t green, uint8_t blue);

 protected:
  bool flush_leds_();
  bool poll_status_();

  // Colours as the unit stores them, little-endian 0x00RRGGBB
  std::array<uint8_t, LED_COUNT * 4> colors_{};
#ifdef USE_BINARY_SENSOR
  std::array<binary_sensor::BinarySensor *, CHANNEL_COUNT> channel_sensors_{};
#endif
  uint32_t on_color_{0};
  uint32_t off_color_{0};
  uint8_t firmware_version_{0};
  uint8_t last_status_{0};
  bool active_low_;
  bool automatic_leds_{false};
  bool host_leds_{false};
  bool has_status_{false};
  bool has_channel_sensor_{false};
  bool leds_dirty_{false};
};

}  // namespace esphome::m5_unit_byte
