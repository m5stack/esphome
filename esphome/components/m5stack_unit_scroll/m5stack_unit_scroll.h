#pragma once

#include "esphome/components/i2c/i2c.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/core/component.h"

namespace esphome::m5stack_unit_scroll {

static constexpr uint8_t SCROLL_VALUE_REG = 0x10;
static constexpr uint8_t SCROLL_BUTTON_REG = 0x20;
static constexpr uint8_t SCROLL_RGB_CONFIG_REG = 0x30;
static constexpr uint8_t SCROLL_RESET_REG = 0x40;
static constexpr uint8_t SCROLL_INCREMENT_REG = 0x50;
static constexpr uint8_t SCROLL_DIRECTION_REG = 0xFB;
static constexpr uint8_t SCROLL_BOOTLOADER_VERSION_REG = 0xFC;
static constexpr uint8_t SCROLL_FIRMWARE_VERSION_REG = 0xFE;

class M5StackUnitScroll final : public i2c::I2CDevice, public Component {
 public:
  void setup() override;
  void dump_config() override;

  void set_initial_direction(bool direction) { this->initial_direction_ = direction; }
  void set_initial_rgb_color(uint8_t red, uint8_t green, uint8_t blue) {
    this->initial_rgb_[0] = red;
    this->initial_rgb_[1] = green;
    this->initial_rgb_[2] = blue;
  }

  bool read_value(uint16_t *value);
  bool set_value(uint16_t value);
  bool read_increment(uint16_t *value);
  bool read_button_state(bool *pressed);
  bool set_rgb(uint8_t red, uint8_t green, uint8_t blue);
  bool read_rgb(uint8_t *red, uint8_t *green, uint8_t *blue);
  bool reset_encoder();
  bool set_direction(bool direction);
  bool read_direction(bool *direction);
  bool read_bootloader_version(uint8_t *version);
  bool read_firmware_version(uint8_t *version);

 protected:
  bool initial_direction_{false};
  uint8_t initial_rgb_[3]{0, 255, 0};
  uint8_t bootloader_version_{0};
  uint8_t firmware_version_{0};
};

class M5StackUnitScrollSensor final : public sensor::Sensor,
                                      public PollingComponent,
                                      public Parented<M5StackUnitScroll> {
 public:
  void update() override;
  void dump_config() override;
};

}  // namespace esphome::m5stack_unit_scroll
