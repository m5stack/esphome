#include "m5stack_unit_acmeasure.h"

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::m5stack_unit_acmeasure {

ESPHOME_LOG_TAG(TAG, "m5stack_unit_acmeasure");

void M5StackUnitACMeasure::setup() {
  if (!this->setup_check(this->read_register(UNIT_ACMEASURE_FIRMWARE_VERSION_REG, &this->firmware_version_, 1) ==
                         i2c::ERROR_OK)) {
    return;
  }
}

void M5StackUnitACMeasure::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Stack Unit ACMeasure:");
  LOG_I2C_DEVICE(this);
  if (!this->is_failed()) {
    ESP_LOGCONFIG(TAG, "  Firmware version: 0x%02X", this->firmware_version_);
  }
  LOG_UPDATE_INTERVAL(this);
  LOG_SENSOR("  ", "Voltage", this->voltage_sensor_);
  LOG_SENSOR("  ", "Current", this->current_sensor_);
  LOG_SENSOR("  ", "Power", this->power_sensor_);
  LOG_SENSOR("  ", "Apparent Power", this->apparent_power_sensor_);
  LOG_SENSOR("  ", "Power Factor", this->power_factor_sensor_);
  LOG_SENSOR("  ", "Energy", this->energy_sensor_);
}

void M5StackUnitACMeasure::update() {
  uint8_t ready;
  const i2c::ErrorCode ready_error = this->read_register(UNIT_ACMEASURE_GET_READY_REG, &ready, 1);
  if (ready_error != i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Reading data-ready state failed: %02X", ready_error);
    this->status_comm_result(false, LOG_STR("Reading data-ready state failed"));
    return;
  }
  if (ready == 0) {
    this->status_comm_result(true);
    return;
  }

  bool ok = true;
  if (this->voltage_sensor_ != nullptr) {
    uint8_t data[2];
    if (this->read_register(UNIT_ACMEASURE_VOLTAGE_REG, data, sizeof(data)) == i2c::ERROR_OK) {
      this->voltage_sensor_->publish_state(encode_uint16(data[1], data[0]) / 100.0f);
    } else {
      ESP_LOGW(TAG, "Reading voltage failed");
      ok = false;
    }
  }

  if (this->current_sensor_ != nullptr) {
    uint8_t data[2];
    if (this->read_register(UNIT_ACMEASURE_CURRENT_REG, data, sizeof(data)) == i2c::ERROR_OK) {
      this->current_sensor_->publish_state(encode_uint16(data[1], data[0]) / 100.0f);
    } else {
      ESP_LOGW(TAG, "Reading current failed");
      ok = false;
    }
  }

  if (this->power_sensor_ != nullptr) {
    uint8_t data[4];
    if (this->read_register(UNIT_ACMEASURE_POWER_REG, data, sizeof(data)) == i2c::ERROR_OK) {
      const uint32_t raw = encode_uint32(data[3], data[2], data[1], data[0]);
      this->power_sensor_->publish_state(raw / 100.0f);
    } else {
      ESP_LOGW(TAG, "Reading active power failed");
      ok = false;
    }
  }

  if (this->apparent_power_sensor_ != nullptr) {
    uint8_t data[4];
    if (this->read_register(UNIT_ACMEASURE_APPARENT_POWER_REG, data, sizeof(data)) == i2c::ERROR_OK) {
      const uint32_t raw = encode_uint32(data[3], data[2], data[1], data[0]);
      this->apparent_power_sensor_->publish_state(raw / 100.0f);
    } else {
      ESP_LOGW(TAG, "Reading apparent power failed");
      ok = false;
    }
  }

  if (this->power_factor_sensor_ != nullptr) {
    uint8_t raw;
    if (this->read_register(UNIT_ACMEASURE_POWER_FACTOR_REG, &raw, 1) == i2c::ERROR_OK) {
      this->power_factor_sensor_->publish_state(raw);
    } else {
      ESP_LOGW(TAG, "Reading power factor failed");
      ok = false;
    }
  }

  if (this->energy_sensor_ != nullptr) {
    uint8_t data[4];
    if (this->read_register(UNIT_ACMEASURE_KWH_REG, data, sizeof(data)) == i2c::ERROR_OK) {
      const uint32_t raw = encode_uint32(data[3], data[2], data[1], data[0]);
      this->energy_sensor_->publish_state(raw / 100.0f);
    } else {
      ESP_LOGW(TAG, "Reading energy failed");
      ok = false;
    }
  }

  this->status_comm_result(ok);
}

}  // namespace esphome::m5stack_unit_acmeasure
