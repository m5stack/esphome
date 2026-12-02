#include "m5_unit_roller485.h"

#include <cmath>

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"
#include "esphome/core/progmem.h"

namespace esphome::m5_unit_roller485 {

ESPHOME_LOG_TAG(TAG, "m5_unit_roller485");

// Indexed by the status the hub works out from REG_SYSTEM_STATUS and REG_ERROR_CODE
PROGMEM_STRING_TABLE(StatusStrings, "Standby", "Running", "Over voltage", "Stalled", "Error");
enum : uint8_t { STATUS_STANDBY, STATUS_RUNNING, STATUS_OVER_VOLTAGE, STATUS_STALLED, STATUS_ERROR };

// REG_OUTPUT to REG_STALL_PROTECTION, read in one transfer
static constexpr size_t SETTINGS_LEN = REG_STALL_PROTECTION + 1;
static constexpr float SCALE = 100.0f;

void M5UnitRoller485::setup() {
  if (!this->connect_())
    this->status_set_warning(LOG_STR(ESP_LOG_MSG_COMM_FAIL));
}

bool M5UnitRoller485::connect_() {
  if (!this->read_bytes(REG_FIRMWARE_VERSION, &this->firmware_version_, 1))
    return false;
#ifdef USE_SWITCH
  // Only on the first connection: later the switches already hold what was last set
  if (!this->connected_once_) {
    if (this->motor_switch_ != nullptr) {
      auto initial = this->motor_switch_->get_initial_state_with_restore_mode();
      if (initial.has_value() && !this->write_u8_(REG_OUTPUT, *initial != this->motor_switch_->is_inverted()))
        return false;
    }
    if (this->stall_protection_switch_ != nullptr) {
      auto initial = this->stall_protection_switch_->get_initial_state_with_restore_mode();
      if (initial.has_value() &&
          !this->write_u8_(REG_STALL_PROTECTION, *initial != this->stall_protection_switch_->is_inverted()))
        return false;
    }
  }
#endif
  this->led_brightness_set_ = false;
  if (this->led_set_ && !this->write_led_())
    return false;
  // Publish every setting again, in case the unit changed while it was away
  this->output_ = this->mode_ = this->stall_protection_ = this->status_ = 0xFF;
  if (!this->read_settings_())
    return false;
#ifdef USE_NUMBER
  for (auto &target : this->target_numbers_) {
    int32_t value;
    if (!this->read_i32_(target.reg, &value))
      return false;
    target.number->publish_state(value / SCALE);
  }
#endif
  this->connected_ = true;
  this->connected_once_ = true;
  this->status_clear_warning();
  return true;
}

void M5UnitRoller485::update() {
  if (!this->connected_) {
    this->connect_();
    return;
  }
  this->comm_result_(this->read_settings_() && this->read_readbacks_());
}

bool M5UnitRoller485::read_settings_() {
  uint8_t data[SETTINGS_LEN];
  if (!this->read_bytes(REG_OUTPUT, data, sizeof(data)))
    return false;
    // The button on the unit switches mode, and a stall switches the motor off, so these change on their own
#ifdef USE_SWITCH
  if (data[REG_OUTPUT] != this->output_ && this->motor_switch_ != nullptr)
    this->motor_switch_->publish_state(data[REG_OUTPUT] != 0);
  if (data[REG_STALL_PROTECTION] != this->stall_protection_ && this->stall_protection_switch_ != nullptr)
    this->stall_protection_switch_->publish_state(data[REG_STALL_PROTECTION] != 0);
#endif
#ifdef USE_SELECT
  // Firmware V4 adds a fifth mode that the M5Unit-Roller library does not list; the select then keeps its state
  const uint8_t mode = data[REG_MODE];
  if (mode != this->mode_ && this->mode_select_ != nullptr && mode >= 1 && mode <= this->mode_select_->size())
    this->mode_select_->publish_state(mode - 1);
#endif
  this->output_ = data[REG_OUTPUT];
  this->mode_ = data[REG_MODE];
  this->stall_protection_ = data[REG_STALL_PROTECTION];

  uint8_t status = STATUS_ERROR;
  if (data[REG_SYSTEM_STATUS] == 0) {
    status = STATUS_STANDBY;
  } else if (data[REG_SYSTEM_STATUS] == 1) {
    status = STATUS_RUNNING;
  } else if (data[REG_ERROR_CODE] & 0x01) {
    status = STATUS_OVER_VOLTAGE;
  } else if (data[REG_ERROR_CODE] & 0x02) {
    status = STATUS_STALLED;
  }
  if (status != this->status_) {
    this->status_ = status;
    ESP_LOGD(TAG, "Status %s (system status %u, error code %u)",
             LOG_STR_ARG(StatusStrings::get_log_str(status, StatusStrings::LAST_INDEX)), data[REG_SYSTEM_STATUS],
             data[REG_ERROR_CODE]);
#ifdef USE_TEXT_SENSOR
    if (this->status_text_sensor_ != nullptr) {
      char text[StatusStrings::MAX_LENGTH + 1];
      ESPHOME_strncpy_P(
          text, reinterpret_cast<ESPHOME_PGM_P>(StatusStrings::get_progmem_str(status, StatusStrings::LAST_INDEX)),
          sizeof(text));
      this->status_text_sensor_->publish_state(text);
    }
#endif
  }
  return true;
}

bool M5UnitRoller485::read_readbacks_() {
#ifdef USE_SENSOR
  struct Readback {
    sensor::Sensor *sensor;
    uint8_t reg;
    float scale;
  };
  const Readback readbacks[] = {
      {this->speed_sensor_, REG_SPEED_READBACK, SCALE},     {this->position_sensor_, REG_POSITION_READBACK, SCALE},
      {this->current_sensor_, REG_CURRENT_READBACK, SCALE}, {this->voltage_sensor_, REG_VOLTAGE, SCALE},
      {this->temperature_sensor_, REG_TEMPERATURE, 1.0f},   {this->encoder_sensor_, REG_ENCODER, 1.0f},
  };
  for (const auto &readback : readbacks) {
    if (readback.sensor == nullptr)
      continue;
    int32_t value;
    if (!this->read_i32_(readback.reg, &value))
      return false;
    readback.sensor->publish_state(value / readback.scale);
  }
#endif
  return true;
}

bool M5UnitRoller485::write_motor(bool on) {
  if (!this->connected_ || !this->comm_result_(this->write_u8_(REG_OUTPUT, on)))
    return false;
  this->output_ = on;
#ifdef USE_SWITCH
  if (this->motor_switch_ != nullptr)
    this->motor_switch_->publish_state(on);
#endif
  return true;
}

bool M5UnitRoller485::write_stall_protection(bool on) {
  if (!this->connected_ || !this->comm_result_(this->write_u8_(REG_STALL_PROTECTION, on)))
    return false;
  this->stall_protection_ = on;
#ifdef USE_SWITCH
  if (this->stall_protection_switch_ != nullptr)
    this->stall_protection_switch_->publish_state(on);
#endif
  return true;
}

bool M5UnitRoller485::write_mode(Mode mode) {
  const auto value = static_cast<uint8_t>(mode);
  if (!this->connected_ || !this->comm_result_(this->write_u8_(REG_MODE, value)))
    return false;
  this->mode_ = value;
#ifdef USE_SELECT
  if (this->mode_select_ != nullptr)
    this->mode_select_->publish_state(value - 1);
#endif
  return true;
}

bool M5UnitRoller485::write_target(uint8_t reg, float value) {
  return this->connected_ && this->comm_result_(this->write_i32_(reg, static_cast<int32_t>(lroundf(value * SCALE))));
}

bool M5UnitRoller485::write_led(uint8_t red, uint8_t green, uint8_t blue) {
  // Held while the unit is away, then written when it answers again
  this->led_[0] = red;
  this->led_[1] = green;
  this->led_[2] = blue;
  this->led_set_ = true;
  return this->connected_ && this->comm_result_(this->write_led_());
}

bool M5UnitRoller485::reset_stall() {
  return this->connected_ && this->comm_result_(this->write_u8_(REG_STALL_RESET, 1));
}

#ifdef USE_NUMBER
void M5UnitRoller485::add_target_number(uint8_t reg, number::Number *number) {
  this->target_numbers_.push_back({reg, number});
}
#endif

bool M5UnitRoller485::write_led_() {
  // The light scales the colour itself, so the unit's brightness stays at full
  if (!this->led_brightness_set_) {
    if (!this->write_u8_(REG_RGB_BRIGHTNESS, 100))
      return false;
    this->led_brightness_set_ = true;
  }
  // B, G, R, then 1 to show this colour instead of the unit's own status colours. The menu on the unit can set the
  // mode back to 0, so it goes with every colour.
  const uint8_t rgb[4] = {this->led_[2], this->led_[1], this->led_[0], 1};
  return this->write_bytes(REG_RGB, rgb, sizeof(rgb));
}

bool M5UnitRoller485::write_u8_(uint8_t reg, uint8_t value) { return this->write_bytes(reg, &value, 1); }

bool M5UnitRoller485::write_i32_(uint8_t reg, int32_t value) {
  const auto raw = static_cast<uint32_t>(value);
  const uint8_t data[4] = {static_cast<uint8_t>(raw), static_cast<uint8_t>(raw >> 8), static_cast<uint8_t>(raw >> 16),
                           static_cast<uint8_t>(raw >> 24)};
  return this->write_bytes(reg, data, sizeof(data));
}

bool M5UnitRoller485::read_i32_(uint8_t reg, int32_t *value) {
  uint8_t data[4];
  if (!this->read_bytes(reg, data, sizeof(data)))
    return false;
  *value = encode_value_le<int32_t>(data);
  return true;
}

bool M5UnitRoller485::comm_result_(bool ok) {
  if (!ok) {
    // update() reconnects and publishes the unit's settings again
    this->connected_ = false;
    this->status_set_warning(LOG_STR(ESP_LOG_MSG_COMM_FAIL));
  }
  return ok;
}

void M5UnitRoller485::dump_config() {
  ESP_LOGCONFIG(TAG,
                "M5Stack Unit Roller485:\n"
                "  Firmware version: %u",
                this->firmware_version_);
  LOG_I2C_DEVICE(this);
  LOG_UPDATE_INTERVAL(this);
#ifdef USE_SENSOR
  LOG_SENSOR("  ", "Speed", this->speed_sensor_);
  LOG_SENSOR("  ", "Position", this->position_sensor_);
  LOG_SENSOR("  ", "Current", this->current_sensor_);
  LOG_SENSOR("  ", "Voltage", this->voltage_sensor_);
  LOG_SENSOR("  ", "Temperature", this->temperature_sensor_);
  LOG_SENSOR("  ", "Encoder", this->encoder_sensor_);
#endif
#ifdef USE_TEXT_SENSOR
  LOG_TEXT_SENSOR("  ", "Status", this->status_text_sensor_);
#endif
#ifdef USE_SWITCH
  LOG_SWITCH("  ", "Motor", this->motor_switch_);
  LOG_SWITCH("  ", "Stall protection", this->stall_protection_switch_);
#endif
#ifdef USE_SELECT
  LOG_SELECT("  ", "Mode", this->mode_select_);
#endif
}

}  // namespace esphome::m5_unit_roller485
