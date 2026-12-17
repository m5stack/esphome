#pragma once

#include "esphome/components/i2c/i2c.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/core/component.h"

namespace esphome::m5stack_unit_step16 {

static constexpr uint8_t STEP16_VALUE_REG = 0x00;
static constexpr uint8_t STEP16_LED_CONFIG_REG = 0x10;
static constexpr uint8_t STEP16_LED_BRIGHTNESS_REG = 0x20;
static constexpr uint8_t STEP16_SWITCH_REG = 0x30;
static constexpr uint8_t STEP16_RGB_CONFIG_REG = 0x40;
static constexpr uint8_t STEP16_RGB_BRIGHTNESS_REG = 0x41;
static constexpr uint8_t STEP16_RGB_VALUE_REG = 0x50;
static constexpr uint8_t STEP16_SAVE_FLASH_REG = 0xF0;
static constexpr uint8_t STEP16_VERSION_REG = 0xFE;

class M5StackUnitStep16 final : public i2c::I2CDevice, public Component {
 public:
  void setup() override;
  void dump_config() override;

  void set_initial_led_brightness(uint8_t brightness) { this->initial_led_brightness_ = brightness; }
  void set_initial_led_enabled(bool enabled) { this->initial_led_enabled_ = enabled; }
  void set_initial_rgb_brightness(uint8_t brightness) { this->initial_rgb_brightness_ = brightness; }
  void set_initial_rgb_enabled(bool enabled) { this->initial_rgb_enabled_ = enabled; }
  void set_initial_rgb_color(uint8_t red, uint8_t green, uint8_t blue) {
    this->initial_rgb_[0] = red;
    this->initial_rgb_[1] = green;
    this->initial_rgb_[2] = blue;
  }

  bool read_value(uint8_t *value);
  bool set_led_config(uint8_t config);
  bool set_led_brightness(uint8_t brightness);
  bool set_switch_state(uint8_t state);
  bool set_rgb_config(uint8_t config);
  bool set_rgb_brightness(uint8_t brightness);
  bool set_rgb(uint8_t red, uint8_t green, uint8_t blue);
  bool read_rgb(uint8_t *red, uint8_t *green, uint8_t *blue);
  bool save_to_flash(uint8_t save);

 protected:
  uint8_t initial_led_brightness_{50};
  bool initial_led_enabled_{true};
  uint8_t initial_rgb_brightness_{50};
  bool initial_rgb_enabled_{true};
  uint8_t initial_rgb_[3]{0, 255, 0};
  uint8_t firmware_version_{0};
};

class M5StackUnitStep16Sensor final : public sensor::Sensor,
                                      public PollingComponent,
                                      public Parented<M5StackUnitStep16> {
 public:
  void update() override;
  void dump_config() override;
};

}  // namespace esphome::m5stack_unit_step16
