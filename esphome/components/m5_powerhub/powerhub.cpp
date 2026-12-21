#include "powerhub.h"
#include "esphome/core/log.h"
namespace esphome::m5_powerhub {
ESPHOME_LOG_TAG(TAG, "m5_powerhub");
#ifdef USE_M5_POWERHUB_BATTERY_LEVEL
float PowerHub::estimate_battery(const MeterRegisters &meters, uint16_t capacity, uint16_t resistance) {
  uint8_t enabled;
  if (!this->status_comm_check(this->read_byte(0x05, &enabled)) || enabled != 1)
    return this->battery_.sample(0, 0, millis(), capacity, resistance);
  return this->battery_.sample(meters.value(0), meters.value(1), millis(), capacity, resistance);
}
#endif
void PowerHub::setup() {
  uint8_t address;
  if (!this->read_byte(0xFF, &address) || address != this->address_) {
    this->mark_failed(LOG_STR("PowerHub address check failed"));
    return;
  }
#ifdef USE_M5_POWERHUB_SWITCHES
  if (this->restore_switches_publisher_ != nullptr)
    this->restore_switches_publisher_();
#endif
#ifdef USE_M5_POWERHUB_BUTTON_PUBLISHER
  if (this->button_publisher_ != nullptr) {
    this->set_interval(20, [this]() {
      uint8_t value;
      if (this->status_comm_check(this->read_byte(0xA0, &value)))
        this->button_publisher_((value & 1) == 0);
    });
  }
#endif
}
void PowerHub::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Stack PowerHub");
  LOG_I2C_DEVICE(this);
  LOG_UPDATE_INTERVAL(this);
}
void PowerHub::update() {
#ifdef USE_M5_POWERHUB_METER_PUBLISHER
  if (this->meter_publisher_ != nullptr) {
    MeterRegisters meters;
    if (!this->status_comm_check(this->read_bytes(0x30, meters.data.data(), meters.data.size())))
      return;
    this->meter_publisher_(meters);
  }
#endif
#ifdef USE_M5_POWERHUB_STATUS_PUBLISHER
  if (this->status_publisher_ != nullptr) {
    StatusRegisters status;
    if (!this->status_comm_check(this->read_bytes(0x50, status.data(), status.size())))
      return;
    // Map reserved byte values to the error code.
    for (auto &field : status)
      field = std::min<uint8_t>(field, 2);
    this->status_publisher_(status);
  }
#endif
#ifdef USE_M5_POWERHUB_USB_PUBLISHER
  if (this->usb_publisher_ != nullptr) {
    uint8_t mode;
    if (!this->status_comm_check(this->read_byte(0x10, &mode) && mode <= 2))
      return;
    this->usb_publisher_(mode);
  }
#endif
#if defined(USE_M5_POWERHUB_OUTPUT_PUBLISHER) || defined(USE_M5_POWERHUB_DIRECTION_PUBLISHER)
  if (!this->read_output_())
    return;
#endif
  this->status_clear_warning();
}
#if defined(USE_M5_POWERHUB_OUTPUT_PUBLISHER) || defined(USE_M5_POWERHUB_DIRECTION_PUBLISHER)
bool PowerHub::read_output_() {
  uint8_t data[5];
  if (!this->status_comm_check(this->read_bytes(0x20, data, sizeof(data)) && data[3] <= 1 && data[4] <= 1))
    return false;
#ifdef USE_M5_POWERHUB_OUTPUT_PUBLISHER
  if (this->output_publisher_ != nullptr)
    this->output_publisher_(decode_word(data), ((data[2] + 1) * 400 + 15) / 31);
#endif
#ifdef USE_M5_POWERHUB_DIRECTION_PUBLISHER
  if (this->direction_publisher_ != nullptr)
    this->direction_publisher_(data[4]);
#endif
  return true;
}

void PowerHub::configure_output(Setting setting, float value) {
  if (this->is_failed() || !std::isfinite(value))
    return;
  uint8_t data[5];
  if (!this->status_comm_check(this->read_bytes(0x20, data, sizeof(data)) && data[3] <= 1 && data[4] <= 1))
    return;
  // Rewriting Output can energize the ports even when the MOSFET was disabled.
  if (setting != Setting::DIRECTION && data[4] == 1 && data[3] == 0) {
    this->status_set_warning(LOG_STR("Select Input before changing disabled output settings"));
    return;
  }
  uint16_t mv = decode_word(data);
  if (setting == Setting::VOLTAGE) {
    if (value < 3000 || value > 20000)
      return;
    mv = 20 * lroundf(value / 20);
    data[0] = static_cast<uint8_t>(mv);
    data[1] = mv >> 8;
    data[2] = std::min(data[2], current_code(mv, 3304));
  } else if (setting == Setting::LIMIT) {
    if (value < 13 || value > 3304 || mv < 3000 || mv > 20000)
      return;
    data[2] = current_code(mv, static_cast<uint16_t>(value));
  } else {
    if (value != 0 && value != 1)
      return;
    if (value == 1 && (mv < 3000 || mv > 20000 || mv % 20 != 0 || data[2] > current_code(mv, 3304))) {
      this->status_set_warning(LOG_STR("Check voltage and current limit before enabling output"));
      return;
    }
    data[3] = static_cast<uint8_t>(value);
    data[4] = static_cast<uint8_t>(value);
  }
  if (this->status_comm_check(this->write_bytes(0x20, data, sizeof(data))) && this->read_output_())
    this->status_clear_warning();
}
#endif
}  // namespace esphome::m5_powerhub
