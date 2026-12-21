#pragma once
#include "esphome/core/defines.h"
#ifdef USE_M5_POWERHUB_BATTERY_LEVEL
#include "battery_estimator.h"
#endif
#include "esphome/core/component.h"
#include "esphome/components/i2c/i2c.h"
#include "esphome/core/helpers.h"
#include <array>
#ifdef USE_M5_POWERHUB_STATUS_PUBLISHER
#include "esphome/core/progmem.h"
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
struct MeterRegisters {
  std::array<uint8_t, 24> data;
  int value(size_t index) const { return decode_meter(this->data.data() + 2 * index, index % 2 != 0); }
};

#ifdef USE_M5_POWERHUB_STATUS_PUBLISHER
using StatusRegisters = std::array<uint8_t, 2>;
PROGMEM_STRING_TABLE(StatusStrings, "No Input", "Input present", "Unknown");
#endif

class PowerHub : public PollingComponent, public i2c::I2CDevice {
 public:
#ifdef USE_M5_POWERHUB_BATTERY_LEVEL
  float estimate_battery(const MeterRegisters &meters, uint16_t capacity, uint16_t resistance);

 protected:
  BatteryEstimator battery_;

 public:
#endif
  void setup() override;
  float get_setup_priority() const override { return setup_priority::HARDWARE + 1; }
  void dump_config() override;
  void update() override;
  bool set_byte(uint8_t reg, uint8_t value) {
    return !this->is_failed() && this->status_comm_result(this->write_byte(reg, value));
  }
#ifdef USE_M5_POWERHUB_METER_PUBLISHER
  HUB_PUBLISHER(meter, const MeterRegisters &)
#endif
#ifdef USE_M5_POWERHUB_STATUS_PUBLISHER
  HUB_PUBLISHER(status, const StatusRegisters &)
#endif
#ifdef USE_M5_POWERHUB_BUTTON_PUBLISHER
  HUB_PUBLISHER(button, bool)
#endif
#ifdef USE_M5_POWERHUB_SWITCHES
  HUB_PUBLISHER(restore_switches)
#endif
#ifdef USE_M5_POWERHUB_DIRECTION_PUBLISHER
  HUB_PUBLISHER(direction, size_t)
#endif
#ifdef USE_M5_POWERHUB_USB_PUBLISHER
  HUB_PUBLISHER(usb, size_t)
#endif
#ifdef USE_M5_POWERHUB_OUTPUT_PUBLISHER
  HUB_PUBLISHER(output, uint16_t, uint16_t)
#endif
#if defined(USE_M5_POWERHUB_OUTPUT_PUBLISHER) || defined(USE_M5_POWERHUB_DIRECTION_PUBLISHER)
  enum class Setting : uint8_t { VOLTAGE, LIMIT, DIRECTION };
  void configure_output(Setting setting, float value);

 protected:
  bool read_output_();
#endif
};
}  // namespace esphome::m5_powerhub
