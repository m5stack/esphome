#include "m5stack_unit_scroll.h"

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::m5stack_unit_scroll {

ESPHOME_LOG_TAG(TAG, "m5stack_unit_scroll");

void M5StackUnitScroll::setup() {
  if (!this->setup_check(this->read_register(SCROLL_BOOTLOADER_VERSION_REG, &this->bootloader_version_, 1) ==
                         i2c::ERROR_OK)) {
    return;
  }
  if (!this->setup_check(this->read_register(SCROLL_FIRMWARE_VERSION_REG, &this->firmware_version_, 1) ==
                         i2c::ERROR_OK)) {
    return;
  }
  if (!this->setup_check(this->set_rgb(this->initial_rgb_[0], this->initial_rgb_[1], this->initial_rgb_[2])))
    return;
  this->setup_check(this->set_direction(this->initial_direction_));
}

void M5StackUnitScroll::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Stack Unit Scroll:");
  LOG_I2C_DEVICE(this);
  if (!this->is_failed()) {
    ESP_LOGCONFIG(TAG, "  Bootloader Version: 0x%02X", this->bootloader_version_);
    ESP_LOGCONFIG(TAG, "  Firmware Version: 0x%02X", this->firmware_version_);
  }
  ESP_LOGCONFIG(TAG, "  Initial Direction: %s",
                this->initial_direction_ ? LOG_STR_LITERAL("BA") : LOG_STR_LITERAL("AB"));
  ESP_LOGCONFIG(TAG, "  Initial RGB: (%u, %u, %u)", this->initial_rgb_[0], this->initial_rgb_[1],
                this->initial_rgb_[2]);
}

bool M5StackUnitScroll::read_value(uint16_t *value) {
  uint8_t data[2];
  const i2c::ErrorCode err = this->read_register(SCROLL_VALUE_REG, data, sizeof(data));
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading encoder value failed: %02X", err);
    return false;
  }
  *value = encode_uint16(data[1], data[0]);
  return true;
}

bool M5StackUnitScroll::set_value(uint16_t value) {
  const uint8_t data[2] = {static_cast<uint8_t>(value), static_cast<uint8_t>(value >> 8)};
  return this->write_register(SCROLL_VALUE_REG, data, sizeof(data)) == i2c::ERROR_OK;
}

bool M5StackUnitScroll::read_increment(uint16_t *value) {
  uint8_t data[2];
  const i2c::ErrorCode err = this->read_register(SCROLL_INCREMENT_REG, data, sizeof(data));
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading incremental value failed: %02X", err);
    return false;
  }
  *value = encode_uint16(data[1], data[0]);
  return true;
}

bool M5StackUnitScroll::read_button_state(bool *pressed) {
  uint8_t state;
  const i2c::ErrorCode err = this->read_register(SCROLL_BUTTON_REG, &state, 1);
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading button state failed: %02X", err);
    return false;
  }
  *pressed = state != 0;
  return true;
}

bool M5StackUnitScroll::set_rgb(uint8_t red, uint8_t green, uint8_t blue) {
  const uint8_t data[4] = {0, red, green, blue};
  return this->write_register(SCROLL_RGB_CONFIG_REG, data, sizeof(data)) == i2c::ERROR_OK;
}

bool M5StackUnitScroll::read_rgb(uint8_t *red, uint8_t *green, uint8_t *blue) {
  uint8_t data[4];
  const i2c::ErrorCode err = this->read_register(SCROLL_RGB_CONFIG_REG, data, sizeof(data));
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading RGB state failed: %02X", err);
    return false;
  }
  *red = data[1];
  *green = data[2];
  *blue = data[3];
  return true;
}

bool M5StackUnitScroll::reset_encoder() {
  const uint8_t reset = 1;
  return this->write_register(SCROLL_RESET_REG, &reset, 1) == i2c::ERROR_OK;
}

bool M5StackUnitScroll::set_direction(bool direction) {
  const uint8_t value = direction ? 1 : 0;
  return this->write_register(SCROLL_DIRECTION_REG, &value, 1) == i2c::ERROR_OK;
}

bool M5StackUnitScroll::read_direction(bool *direction) {
  uint8_t value;
  const i2c::ErrorCode err = this->read_register(SCROLL_DIRECTION_REG, &value, 1);
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading direction failed: %02X", err);
    return false;
  }
  *direction = value != 0;
  return true;
}

bool M5StackUnitScroll::read_bootloader_version(uint8_t *version) {
  return this->read_register(SCROLL_BOOTLOADER_VERSION_REG, version, 1) == i2c::ERROR_OK;
}

bool M5StackUnitScroll::read_firmware_version(uint8_t *version) {
  return this->read_register(SCROLL_FIRMWARE_VERSION_REG, version, 1) == i2c::ERROR_OK;
}

void M5StackUnitScrollSensor::update() {
  uint16_t value;
  if (!this->status_comm_result(this->parent_->read_value(&value)))
    return;
  this->publish_state(value);
}

void M5StackUnitScrollSensor::dump_config() {
  LOG_SENSOR("", "M5Stack Unit Scroll", this);
  LOG_UPDATE_INTERVAL(this);
}

}  // namespace esphome::m5stack_unit_scroll
