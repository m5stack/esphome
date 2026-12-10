#include "m5stack_unit_encoder.h"

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::m5stack_unit_encoder {

ESPHOME_LOG_TAG(TAG, "m5stack_unit_encoder");

void M5StackUnitEncoder::setup() {
  const i2c::ErrorCode err = this->read(nullptr, 0);
  if (err != i2c::ERROR_OK) {
    ESP_LOGE(TAG, "I2C error %02X", err);
    this->mark_failed(LOG_STR(ESP_LOG_MSG_COMM_FAIL));
  }
}

void M5StackUnitEncoder::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Stack Unit Encoder:");
  LOG_I2C_DEVICE(this);
}

bool M5StackUnitEncoder::read_encoder_value(int16_t *value) {
  uint8_t data[2];
  const i2c::ErrorCode err = this->read_register(ENCODER_VALUE_REG, data, sizeof(data));
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading encoder value failed: %02X", err);
    return false;
  }
  *value = static_cast<int16_t>(encode_uint16(data[1], data[0]));
  return true;
}

bool M5StackUnitEncoder::read_button_pressed(bool *pressed) {
  uint8_t data;
  const i2c::ErrorCode err = this->read_register(ENCODER_BUTTON_REG, &data, 1);
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading button state failed: %02X", err);
    return false;
  }
  *pressed = data != 0;
  return true;
}

bool M5StackUnitEncoder::set_led_channel(uint8_t led_index, LedColorChannel channel, float state) {
  if (led_index >= 2)
    return false;

  this->led_color_[led_index][channel] = static_cast<uint8_t>(clamp(state, 0.0f, 1.0f) * 255.0f);
  return this->write_led_color_(led_index);
}

// Firmware register index 1 selects LED 0 and index 2 selects LED 1; index 0 addresses both LEDs.
bool M5StackUnitEncoder::write_led_color_(uint8_t led_index) {
  const uint8_t data[4] = {
      static_cast<uint8_t>(led_index + 1),
      this->led_color_[led_index][LED_RED],
      this->led_color_[led_index][LED_GREEN],
      this->led_color_[led_index][LED_BLUE],
  };
  const i2c::ErrorCode err = this->write_register(ENCODER_RGB_LED_REG, data, sizeof(data));
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Writing LED color for index %u failed: %02X", led_index, err);
    return false;
  }
  return true;
}

bool M5StackUnitEncoder::set_work_mode(uint8_t mode) {
  const i2c::ErrorCode err = this->write_register(ENCODER_MODE_REG, &mode, 1);
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Setting work mode failed: %02X", err);
    return false;
  }
  return true;
}

void M5StackUnitEncoderSensor::update() {
  int16_t value;
  if (!this->status_comm_result(this->parent_->read_encoder_value(&value)))
    return;
  this->publish_state(value);
}

void M5StackUnitEncoderSensor::dump_config() {
  LOG_SENSOR("", "M5Stack Unit Encoder", this);
  LOG_UPDATE_INTERVAL(this);
}

void M5StackUnitEncoderButton::update() {
  bool pressed;
  if (!this->status_comm_result(this->parent_->read_button_pressed(&pressed), LOG_STR("Reading button state failed")))
    return;
  this->publish_state(pressed);
}

void M5StackUnitEncoderButton::dump_config() {
  LOG_BINARY_SENSOR("", "M5Stack Unit Encoder Button", this);
  LOG_UPDATE_INTERVAL(this);
}

}  // namespace esphome::m5stack_unit_encoder
