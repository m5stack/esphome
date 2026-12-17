#include "m5stack_unit_step16.h"

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::m5stack_unit_step16 {

ESPHOME_LOG_TAG(TAG, "m5stack_unit_step16");

void M5StackUnitStep16::setup() {
  if (!this->setup_check(this->read_register(STEP16_VERSION_REG, &this->firmware_version_, 1) == i2c::ERROR_OK))
    return;

  if (this->initial_led_enabled_) {
    if (!this->setup_check(this->set_led_config(0xFF)))
      return;
    if (!this->setup_check(this->set_led_brightness(this->initial_led_brightness_)))
      return;
  } else {
    if (!this->setup_check(this->set_led_config(0x00)))
      return;
  }

  if (this->initial_rgb_enabled_) {
    if (!this->setup_check(this->set_rgb_config(1)))
      return;
    if (!this->setup_check(this->set_rgb_brightness(this->initial_rgb_brightness_)))
      return;
    this->setup_check(this->set_rgb(this->initial_rgb_[0], this->initial_rgb_[1], this->initial_rgb_[2]));
  } else {
    this->setup_check(this->set_rgb_config(0));
  }
}

void M5StackUnitStep16::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Stack Unit Step16:");
  LOG_I2C_DEVICE(this);
  if (!this->is_failed()) {
    ESP_LOGCONFIG(TAG, "  Firmware Version: 0x%02X", this->firmware_version_);
  }
  ESP_LOGCONFIG(TAG,
                "  LED Enabled: %s\n"
                "  LED Brightness: %u%%\n"
                "  RGB Enabled: %s\n"
                "  RGB Brightness: %u%%\n"
                "  RGB Color: (%u, %u, %u)",
                YESNO(this->initial_led_enabled_), this->initial_led_brightness_, YESNO(this->initial_rgb_enabled_),
                this->initial_rgb_brightness_, this->initial_rgb_[0], this->initial_rgb_[1], this->initial_rgb_[2]);
}

bool M5StackUnitStep16::read_value(uint8_t *value) {
  return this->read_register(STEP16_VALUE_REG, value, 1) == i2c::ERROR_OK;
}

bool M5StackUnitStep16::set_led_config(uint8_t config) {
  return this->write_register(STEP16_LED_CONFIG_REG, &config, 1) == i2c::ERROR_OK;
}

bool M5StackUnitStep16::set_led_brightness(uint8_t brightness) {
  brightness = std::min<uint8_t>(brightness, 100);
  return this->write_register(STEP16_LED_BRIGHTNESS_REG, &brightness, 1) == i2c::ERROR_OK;
}

bool M5StackUnitStep16::set_switch_state(uint8_t state) {
  return this->write_register(STEP16_SWITCH_REG, &state, 1) == i2c::ERROR_OK;
}

bool M5StackUnitStep16::set_rgb_config(uint8_t config) {
  return this->write_register(STEP16_RGB_CONFIG_REG, &config, 1) == i2c::ERROR_OK;
}

bool M5StackUnitStep16::set_rgb_brightness(uint8_t brightness) {
  brightness = std::min<uint8_t>(brightness, 100);
  return this->write_register(STEP16_RGB_BRIGHTNESS_REG, &brightness, 1) == i2c::ERROR_OK;
}

bool M5StackUnitStep16::set_rgb(uint8_t red, uint8_t green, uint8_t blue) {
  const uint8_t rgb[3] = {red, green, blue};
  return this->write_register(STEP16_RGB_VALUE_REG, rgb, sizeof(rgb)) == i2c::ERROR_OK;
}

bool M5StackUnitStep16::read_rgb(uint8_t *red, uint8_t *green, uint8_t *blue) {
  uint8_t rgb[3];
  const i2c::ErrorCode err = this->read_register(STEP16_RGB_VALUE_REG, rgb, sizeof(rgb));
  if (err != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading RGB value failed: %02X", err);
    return false;
  }
  *red = rgb[0];
  *green = rgb[1];
  *blue = rgb[2];
  return true;
}

bool M5StackUnitStep16::save_to_flash(uint8_t save) {
  if (this->write_register(STEP16_SAVE_FLASH_REG, &save, 1) != i2c::ERROR_OK)
    return false;
  // The module needs time to commit this register write. This method is not called from update().
  delay(50);  // NOLINT: the module needs this settle time after saving; this method is not called from update()
  return true;
}

void M5StackUnitStep16Sensor::update() {
  uint8_t value;
  if (!this->status_comm_result(this->parent_->read_value(&value)))
    return;
  this->publish_state(value);
}

void M5StackUnitStep16Sensor::dump_config() {
  LOG_SENSOR("", "M5Stack Unit Step16", this);
  LOG_UPDATE_INTERVAL(this);
}

}  // namespace esphome::m5stack_unit_step16
