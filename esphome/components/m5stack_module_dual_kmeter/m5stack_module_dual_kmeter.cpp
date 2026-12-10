/*
 * SPDX-FileCopyrightText: 2026 M5Stack Technology CO LTD
 *
 * SPDX-License-Identifier: MIT
 */

#include "m5stack_module_dual_kmeter.h"

#include "esphome/core/application.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::m5stack_module_dual_kmeter {

ESPHOME_LOG_TAG(TAG, "m5stack_module_dual_kmeter");

static constexpr uint8_t REG_TEMP_CELSIUS = 0x00;
static constexpr uint8_t REG_TEMP_FAHRENHEIT = 0x04;
static constexpr uint8_t REG_INTERNAL_TEMP_CELSIUS = 0x10;
static constexpr uint8_t REG_INTERNAL_TEMP_FAHRENHEIT = 0x14;
static constexpr uint8_t REG_KMETER_SELECT = 0x20;
static constexpr uint8_t REG_KMETER_READY = 0x30;
static constexpr uint8_t REG_TEMP_CELSIUS_STRING = 0x40;
static constexpr uint8_t REG_TEMP_FAHRENHEIT_STRING = 0x50;
static constexpr uint8_t REG_INTERNAL_TEMP_CELSIUS_STRING = 0x60;
static constexpr uint8_t REG_INTERNAL_TEMP_FAHRENHEIT_STRING = 0x70;
static constexpr uint8_t REG_FIRMWARE_VERSION = 0xFE;
static constexpr uint32_t SAMPLING_TIMEOUT_MS = 300;

void M5StackModuleDualKmeter::setup() {
  this->setup_check(this->read_register(REG_FIRMWARE_VERSION, &this->firmware_version_, 1) == i2c::ERROR_OK);
}

void M5StackModuleDualKmeter::update() {
  if (this->channel_ == INTERNAL) {
    const auto value =
        this->read_temperature_(this->unit_ == CELSIUS ? REG_INTERNAL_TEMP_CELSIUS : REG_INTERNAL_TEMP_FAHRENHEIT);
    if (!value.has_value()) {
      this->status_comm_result(false, LOG_STR("Reading internal temperature failed"));
      return;
    }
    this->publish_state(*value * 0.01f);
    this->status_comm_result(true);
    return;
  }

  if (!this->write_kmeter_select_())
    return;
  this->sampling_ = true;
  this->sampling_start_ = App.get_loop_component_start_time();
}

void M5StackModuleDualKmeter::loop() {
  if (!this->sampling_)
    return;

  bool ready;
  if (!this->read_ready_flag_(&ready)) {
    ESP_LOGW(TAG, "Reading Kmeter ready flag failed");
    this->sampling_ = false;
    this->status_comm_result(false, LOG_STR("Reading Kmeter ready flag failed"));
    return;
  }
  if (!ready) {
    if (App.get_loop_component_start_time() - this->sampling_start_ >= SAMPLING_TIMEOUT_MS) {
      ESP_LOGW(TAG, "Kmeter sampling timed out");
      this->sampling_ = false;
      this->status_set_warning(LOG_STR("Kmeter sampling timed out"));
    }
    return;
  }

  const auto value = this->read_temperature_(this->unit_ == CELSIUS ? REG_TEMP_CELSIUS : REG_TEMP_FAHRENHEIT);
  this->sampling_ = false;
  if (!value.has_value()) {
    this->status_comm_result(false, LOG_STR("Reading thermocouple temperature failed"));
    return;
  }
  this->publish_state(*value * 0.01f);
  this->status_comm_result(true);
}

void M5StackModuleDualKmeter::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Stack Module Dual Kmeter:");
  LOG_SENSOR("", "Temperature", this);
  LOG_I2C_DEVICE(this);
  if (!this->is_failed()) {
    ESP_LOGCONFIG(TAG, "  Firmware Version: 0x%02X", this->firmware_version_);
  }
  ESP_LOGCONFIG(TAG, "  Channel: %u", this->channel_);
  ESP_LOGCONFIG(TAG, "  Unit: %s", this->unit_ == CELSIUS ? LOG_STR_LITERAL("Celsius") : LOG_STR_LITERAL("Fahrenheit"));
  LOG_UPDATE_INTERVAL(this);
}

optional<int32_t> M5StackModuleDualKmeter::read_temperature_(uint8_t reg) {
  uint8_t data[4];
  if (this->read_register(reg, data, sizeof(data)) != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading temperature register 0x%02X failed", reg);
    this->status_comm_result(false, LOG_STR("Reading temperature failed"));
    return {};
  }
  this->status_comm_result(true);
  return static_cast<int32_t>(encode_uint32(data[3], data[2], data[1], data[0]));
}

bool M5StackModuleDualKmeter::write_kmeter_select_() {
  const uint8_t value = static_cast<uint8_t>(this->channel_);
  if (this->write_register(REG_KMETER_SELECT, &value, 1) != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Writing Kmeter select register failed");
    this->status_comm_result(false, LOG_STR("Writing Kmeter select register failed"));
    return false;
  }
  return true;
}

bool M5StackModuleDualKmeter::read_ready_flag_(bool *ready) {
  uint8_t value;
  if (this->read_register(REG_KMETER_READY, &value, 1) != i2c::ERROR_OK)
    return false;
  *ready = value == 0;
  return true;
}

float M5StackModuleDualKmeter::get_thermocouple_temp() {
  const auto value = this->read_temperature_(this->unit_ == CELSIUS ? REG_TEMP_CELSIUS : REG_TEMP_FAHRENHEIT);
  return value.has_value() ? *value * 0.01f : NAN;
}

float M5StackModuleDualKmeter::get_internal_temp() {
  const auto value =
      this->read_temperature_(this->unit_ == CELSIUS ? REG_INTERNAL_TEMP_CELSIUS : REG_INTERNAL_TEMP_FAHRENHEIT);
  return value.has_value() ? *value * 0.01f : NAN;
}

const char *M5StackModuleDualKmeter::get_thermocouple_temp_str() {
  const uint8_t reg = this->unit_ == CELSIUS ? REG_TEMP_CELSIUS_STRING : REG_TEMP_FAHRENHEIT_STRING;
  return this->read_temperature_string_(reg, this->temperature_string_) ? this->temperature_string_ : "Unknown";
}

const char *M5StackModuleDualKmeter::get_internal_temp_str() {
  const uint8_t reg = this->unit_ == CELSIUS ? REG_INTERNAL_TEMP_CELSIUS_STRING : REG_INTERNAL_TEMP_FAHRENHEIT_STRING;
  return this->read_temperature_string_(reg, this->internal_temperature_string_) ? this->internal_temperature_string_
                                                                                 : "Unknown";
}

bool M5StackModuleDualKmeter::read_temperature_string_(uint8_t reg, char *destination) {
  uint8_t data[8];
  if (this->read_register(reg, data, sizeof(data)) != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading temperature string register 0x%02X failed", reg);
    this->status_comm_result(false, LOG_STR("Reading temperature string failed"));
    return false;
  }
  this->status_comm_result(true);
  this->format_temperature_string_(data, destination);
  return true;
}

void M5StackModuleDualKmeter::format_temperature_string_(const uint8_t *source, char *destination) {
  size_t out = 0;
  if (source[0] == '-')
    destination[out++] = '-';

  size_t first_digit = 1;
  while (first_digit < 5 && source[first_digit] == '0')
    first_digit++;

  if (first_digit == 5) {
    destination[out++] = '0';
  } else {
    for (size_t i = first_digit; i < 5; i++)
      destination[out++] = source[i];
  }

  destination[out++] = source[5];
  destination[out++] = source[6];
  destination[out++] = source[7];
  destination[out] = '\0';
}

}  // namespace esphome::m5stack_module_dual_kmeter
