/*
 * SPDX-FileCopyrightText: 2026 M5Stack Technology CO LTD
 *
 * SPDX-License-Identifier: MIT
 */
#pragma once

#include "esphome/components/i2c/i2c.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/core/component.h"
#include "esphome/core/optional.h"

namespace esphome::m5stack_module_dual_kmeter {

enum KmeterChannel : uint8_t {
  KMETER_1 = 0,
  KMETER_2 = 1,
  INTERNAL = 2,
};

enum KmeterUnit : uint8_t {
  CELSIUS = 0,
  FAHRENHEIT = 1,
};

class M5StackModuleDualKmeter final : public sensor::Sensor, public PollingComponent, public i2c::I2CDevice {
 public:
  void setup() override;
  void loop() override;
  void update() override;
  void dump_config() override;

  void set_kmeter_unit(KmeterUnit unit) { this->unit_ = unit; }
  void set_kmeter_channel(KmeterChannel channel) { this->channel_ = channel; }
  float get_thermocouple_temp();
  float get_internal_temp();
  const char *get_thermocouple_temp_str();
  const char *get_internal_temp_str();

 protected:
  optional<int32_t> read_temperature_(uint8_t reg);
  bool write_kmeter_select_();
  bool read_ready_flag_(bool *ready);
  bool read_temperature_string_(uint8_t reg, char *destination);
  void format_temperature_string_(const uint8_t *source, char *destination);

  char temperature_string_[9]{};
  char internal_temperature_string_[9]{};
  KmeterUnit unit_{CELSIUS};
  KmeterChannel channel_{KMETER_1};
  uint8_t firmware_version_{0};
  bool sampling_{false};
  uint32_t sampling_start_{0};
};

}  // namespace esphome::m5stack_module_dual_kmeter
