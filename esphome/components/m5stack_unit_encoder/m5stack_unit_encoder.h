#pragma once

#include "esphome/components/binary_sensor/binary_sensor.h"
#include "esphome/components/i2c/i2c.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/core/component.h"

namespace esphome::m5stack_unit_encoder {

static constexpr uint8_t ENCODER_MODE_REG = 0x00;
static constexpr uint8_t ENCODER_VALUE_REG = 0x10;
static constexpr uint8_t ENCODER_BUTTON_REG = 0x20;
static constexpr uint8_t ENCODER_RGB_LED_REG = 0x30;

enum LedColorChannel : uint8_t {
  LED_RED = 0,
  LED_GREEN = 1,
  LED_BLUE = 2,
};

class M5StackUnitEncoder final : public i2c::I2CDevice, public Component {
 public:
  void setup() override;
  void dump_config() override;

  bool read_encoder_value(int16_t *value);
  bool read_button_pressed(bool *pressed);
  bool set_led_channel(uint8_t led_index, LedColorChannel channel, float state);
  bool set_work_mode(uint8_t mode);

 protected:
  bool write_led_color_(uint8_t led_index);

  uint8_t led_color_[2][3]{{0}};
};

class M5StackUnitEncoderSensor final : public sensor::Sensor,
                                       public PollingComponent,
                                       public Parented<M5StackUnitEncoder> {
 public:
  void update() override;
  void dump_config() override;
};

class M5StackUnitEncoderButton final : public binary_sensor::BinarySensor,
                                       public PollingComponent,
                                       public Parented<M5StackUnitEncoder> {
 public:
  void update() override;
  void dump_config() override;
};

}  // namespace esphome::m5stack_unit_encoder
