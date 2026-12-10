#include "m5stack_unit_joystick2.h"

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::m5stack_unit_joystick2 {

ESPHOME_LOG_TAG(TAG, "m5stack_unit_joystick2");

static constexpr uint8_t JOYSTICK2_ADC_12BIT_REG = 0x00;
static constexpr uint8_t JOYSTICK2_ADC_8BIT_REG = 0x10;
static constexpr uint8_t JOYSTICK2_BUTTON_REG = 0x20;
static constexpr uint8_t JOYSTICK2_LIGHT_B_REG = 0x30;
static constexpr uint8_t JOYSTICK2_LIGHT_G_REG = 0x31;
static constexpr uint8_t JOYSTICK2_LIGHT_R_REG = 0x32;
static constexpr uint8_t JOYSTICK2_OFFSET_12BIT_REG = 0x50;
static constexpr uint8_t JOYSTICK2_OFFSET_8BIT_REG = 0x60;
static constexpr uint8_t JOYSTICK2_FIRMWARE_VERSION_REG = 0xFE;

void M5StackUnitJoystick2::setup() {
  if (!this->setup_check(this->read_register(JOYSTICK2_FIRMWARE_VERSION_REG, &this->firmware_version_, 1) ==
                         i2c::ERROR_OK)) {
    return;
  }
}

void M5StackUnitJoystick2::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Stack Unit Joystick2:");
  LOG_I2C_DEVICE(this);
  if (!this->is_failed()) {
    ESP_LOGCONFIG(TAG, "  Firmware version: %u", this->firmware_version_);
  }
}

bool M5StackUnitJoystick2::read_axis_value(Axis axis, OutputMode mode, float *value) {
  const uint8_t axis_offset = axis == AXIS_X ? 0 : (mode == MODE_ADC_8BIT || mode == MODE_OFFSET_8BIT ? 1 : 2);
  uint8_t data[2];
  i2c::ErrorCode err;

  switch (mode) {
    case MODE_ADC_16BIT:
      err = this->read_register(JOYSTICK2_ADC_12BIT_REG + axis_offset, data, sizeof(data));
      if (err == i2c::ERROR_OK)
        *value = encode_uint16(data[1], data[0]);
      break;
    case MODE_ADC_8BIT:
      err = this->read_register(JOYSTICK2_ADC_8BIT_REG + axis_offset, data, 1);
      if (err == i2c::ERROR_OK)
        *value = data[0];
      break;
    case MODE_OFFSET_12BIT:
      err = this->read_register(JOYSTICK2_OFFSET_12BIT_REG + axis_offset, data, sizeof(data));
      if (err == i2c::ERROR_OK)
        *value = static_cast<int16_t>(encode_uint16(data[1], data[0]));
      break;
    case MODE_OFFSET_8BIT:
      err = this->read_register(JOYSTICK2_OFFSET_8BIT_REG + axis_offset, data, 1);
      if (err == i2c::ERROR_OK)
        *value = static_cast<int8_t>(data[0]);
      break;
      // All enum values are handled above. Keep an error for a corrupt runtime value.
    default:
      ESP_LOGW(TAG, "Unsupported axis output mode %u", mode);
      return false;
  }

  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading joystick axis failed: %02X", err);
    return false;
  }
  return true;
}

bool M5StackUnitJoystick2::read_button_pressed(bool *pressed) {
  uint8_t button;
  const i2c::ErrorCode err = this->read_register(JOYSTICK2_BUTTON_REG, &button, 1);
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading joystick button failed: %02X", err);
    return false;
  }
  // The device returns 0 while the button is pressed.
  *pressed = button == 0;
  return true;
}

bool M5StackUnitJoystick2::write_rgb_channel(RGBChannel channel, uint8_t value) {
  uint8_t reg;
  switch (channel) {
    case CHANNEL_R:
      reg = JOYSTICK2_LIGHT_R_REG;
      break;
    case CHANNEL_G:
      reg = JOYSTICK2_LIGHT_G_REG;
      break;
    case CHANNEL_B:
      reg = JOYSTICK2_LIGHT_B_REG;
      break;
    default:
      ESP_LOGW(TAG, "Unknown RGB channel %u", channel);
      return false;
  }

  const i2c::ErrorCode err = this->write_register(reg, &value, 1);
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Writing RGB channel failed: %02X", err);
    return false;
  }
  return true;
}

void M5StackUnitJoystick2Sensor::update() {
  float value;
  if (!this->status_comm_result(this->parent_->read_axis_value(this->axis_, this->mode_, &value)))
    return;
  this->publish_state(value);
}

void M5StackUnitJoystick2Sensor::dump_config() {
  LOG_SENSOR("", "M5Stack Unit Joystick2 Axis", this);
  ESP_LOGCONFIG(TAG, "  Axis: %s", this->axis_ == AXIS_X ? LOG_STR_LITERAL("X") : LOG_STR_LITERAL("Y"));
  ESP_LOGCONFIG(TAG, "  Mode: %u", this->mode_);
  LOG_UPDATE_INTERVAL(this);
}

void M5StackUnitJoystick2Button::update() {
  bool pressed;
  if (!this->status_comm_result(this->parent_->read_button_pressed(&pressed)))
    return;
  this->publish_state(pressed);
}

void M5StackUnitJoystick2Button::dump_config() {
  LOG_BINARY_SENSOR("", "M5Stack Unit Joystick2 Button", this);
  LOG_UPDATE_INTERVAL(this);
}

}  // namespace esphome::m5stack_unit_joystick2
