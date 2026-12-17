#pragma once
#include "esphome/core/component.h"
#include "esphome/components/i2c/i2c.h"
#ifdef USE_SENSOR
#include "esphome/components/sensor/sensor.h"
#endif
#ifdef USE_BINARY_SENSOR
#include "esphome/components/binary_sensor/binary_sensor.h"
#endif
#ifdef USE_TEXT_SENSOR
#include "esphome/components/text_sensor/text_sensor.h"
#endif
#ifdef USE_NUMBER
#include "esphome/components/number/number.h"
#endif
#ifdef USE_SELECT
#include "esphome/components/select/select.h"
#endif

namespace esphome::m5_powerhub {
constexpr uint16_t decode_word(const uint8_t *p) { return p[0] | (p[1] << 8); }
constexpr int decode_meter(const uint8_t *p, bool current) {
  return current ? static_cast<int16_t>(decode_word(p)) : decode_word(p);
}
// One current step is 8/0.62 mA. Round down to stay under both limits.
constexpr uint8_t current_code(uint16_t mv, uint16_t ma) {
  const uint32_t requested = ma * 31U / 400;
  const uint32_t allowed = 620000000U / (400U * mv);
  return std::min(requested, allowed) - 1;
}
class PowerHub : public PollingComponent, public i2c::I2CDevice {
 public:
  void setup() override;
  float get_setup_priority() const override { return setup_priority::HARDWARE + 1; }
  void dump_config() override;
  void update() override;
  bool set_byte(uint8_t reg, uint8_t value) {
    return !this->is_failed() && this->status_comm_result(this->write_byte(reg, value));
  }
#ifdef USE_SENSOR
  void set_meter(uint8_t index, sensor::Sensor *sensor) { this->meters_[index] = sensor; }
#endif
#ifdef USE_BINARY_SENSOR
  void set_button(binary_sensor::BinarySensor *button) { this->button_ = button; }
#endif
#ifdef USE_TEXT_SENSOR
  void set_charge_status(text_sensor::TextSensor *sensor) { this->charge_ = sensor; }
  void set_vin_status(text_sensor::TextSensor *sensor) { this->vin_ = sensor; }
#endif
#ifdef USE_NUMBER
  void set_voltage(number::Number *n) { this->voltage_ = n; }
  void set_limit(number::Number *n) { this->limit_ = n; }
  void configure_output(bool voltage, float value);
#endif
#ifdef USE_SELECT
  void set_usb_mode(select::Select *s) { this->usb_ = s; }
#endif
 protected:
#ifdef USE_SENSOR
  sensor::Sensor *meters_[12]{};
#endif
#ifdef USE_BINARY_SENSOR
  binary_sensor::BinarySensor *button_{nullptr};
#endif
#ifdef USE_TEXT_SENSOR
  text_sensor::TextSensor *charge_{nullptr};
  text_sensor::TextSensor *vin_{nullptr};
#endif
#ifdef USE_NUMBER
  bool read_output_();
  number::Number *voltage_{nullptr};
  number::Number *limit_{nullptr};
#endif
#ifdef USE_SELECT
  select::Select *usb_{nullptr};
#endif
};
}  // namespace esphome::m5_powerhub
