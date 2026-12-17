#pragma once

#include "esphome/components/binary_sensor/binary_sensor.h"
#include "esphome/components/i2c/i2c.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/core/component.h"

namespace esphome::m5stack_unit_joystick2 {

enum Axis : uint8_t {
  AXIS_X = 0,
  AXIS_Y = 1,
};

enum OutputMode : uint8_t {
  MODE_ADC_16BIT = 0,
  MODE_ADC_8BIT = 1,
  MODE_OFFSET_12BIT = 2,
  MODE_OFFSET_8BIT = 3,
};

enum RGBChannel : uint8_t {
  CHANNEL_R = 0,
  CHANNEL_G = 1,
  CHANNEL_B = 2,
};

class M5StackUnitJoystick2 final : public i2c::I2CDevice, public Component {
 public:
  void setup() override;
  void dump_config() override;

  bool read_axis_value(Axis axis, OutputMode mode, float *value);
  bool read_button_pressed(bool *pressed);
  bool write_rgb_channel(RGBChannel channel, uint8_t value);

 protected:
  uint8_t firmware_version_{0};
};

class M5StackUnitJoystick2Sensor final : public sensor::Sensor,
                                         public PollingComponent,
                                         public Parented<M5StackUnitJoystick2> {
 public:
  void set_axis(Axis axis) { this->axis_ = axis; }
  void set_mode(OutputMode mode) { this->mode_ = mode; }

  void update() override;
  void dump_config() override;

 protected:
  Axis axis_{AXIS_X};
  OutputMode mode_{MODE_OFFSET_12BIT};
};

class M5StackUnitJoystick2Button final : public binary_sensor::BinarySensor,
                                         public PollingComponent,
                                         public Parented<M5StackUnitJoystick2> {
 public:
  void update() override;
  void dump_config() override;
};

}  // namespace esphome::m5stack_unit_joystick2
