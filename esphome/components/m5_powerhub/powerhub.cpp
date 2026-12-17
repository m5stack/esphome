#include "powerhub.h"
#include "esphome/core/log.h"
namespace esphome::m5_powerhub {
ESPHOME_LOG_TAG(TAG, "m5_powerhub");
void PowerHub::setup() {
  uint8_t address;
  if (!this->read_byte(0xFF, &address) || address != this->address_) {
    this->mark_failed(LOG_STR("PowerHub address check failed"));
    return;
  }
#ifdef USE_BINARY_SENSOR
  if (this->button_ != nullptr) {
    this->set_interval(20, [this]() {
      uint8_t value;
      if (this->status_comm_check(this->read_byte(0xA0, &value)))
        this->button_->publish_state((value & 1) == 0);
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
#ifdef USE_SENSOR
  if (std::any_of(std::begin(this->meters_), std::end(this->meters_), [](auto *s) { return s != nullptr; })) {
    uint8_t data[24];
    if (!this->status_comm_check(this->read_bytes(0x30, data, sizeof(data))))
      return;
    for (size_t i = 0; i < 12; i++) {
      if (this->meters_[i] != nullptr)
        this->meters_[i]->publish_state(decode_meter(data + 2 * i, i % 2 != 0));
    }
  }
#endif
#ifdef USE_TEXT_SENSOR
  if (this->charge_ != nullptr || this->vin_ != nullptr) {
    uint8_t data[2];
    if (!this->status_comm_check(this->read_bytes(0x50, data, 2)))
      return;
    if (this->charge_ != nullptr)
      this->charge_->publish_state(data[0] == 1 ? "Charging" : data[0] == 0 ? "Not charging" : "Unknown");
    if (this->vin_ != nullptr)
      this->vin_->publish_state(data[1] == 1 ? "Input present" : data[1] == 0 ? "No Input" : "Unknown");
  }
#endif
#ifdef USE_SELECT
  if (this->usb_ != nullptr) {
    uint8_t mode;
    if (!this->status_comm_check(this->read_byte(0x10, &mode) && mode <= 2))
      return;
    this->usb_->publish_state(static_cast<size_t>(mode));
  }
#endif
#ifdef USE_NUMBER
  if ((this->voltage_ != nullptr || this->limit_ != nullptr) && !this->read_output_())
    return;
#endif
  this->status_clear_warning();
}
#ifdef USE_NUMBER
bool PowerHub::read_output_() {
  uint8_t data[3];
  if (!this->status_comm_check(this->read_bytes(0x20, data, 3)))
    return false;
  if (this->voltage_ != nullptr)
    this->voltage_->publish_state(decode_word(data));
  if (this->limit_ != nullptr)
    this->limit_->publish_state(roundf((data[2] + 1) * 400.0f / 31));
  return true;
}
void PowerHub::configure_output(bool voltage, float value) {
  if (this->is_failed() || !std::isfinite(value))
    return;
  uint8_t data[3];
  if (!this->status_comm_check(this->read_bytes(0x20, data, 3)))
    return;
  uint16_t mv = decode_word(data);
  if (voltage) {
    if (value < 3000 || value > 20000)
      return;
    mv = 20 * lroundf(value / 20);
    data[0] = static_cast<uint8_t>(mv);
    data[1] = mv >> 8;
    data[2] = std::min(data[2], current_code(mv, 3304));
  } else {
    if (value < 13 || value > 3304 || mv < 3000 || mv > 20000) {
      this->status_set_warning(LOG_STR("Invalid output setting"));
      return;
    }
    data[2] = current_code(mv, static_cast<uint16_t>(value));
  }
  if (this->status_comm_check(this->write_bytes(0x20, data, 3)) && this->read_output_())
    this->status_clear_warning();
}
#endif
}  // namespace esphome::m5_powerhub
