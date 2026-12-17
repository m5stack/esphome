#pragma once

#include "esphome/components/i2c/i2c.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/core/component.h"

namespace esphome::m5stack_unit_acmeasure {

static constexpr uint8_t UNIT_ACMEASURE_VOLTAGE_REG = 0x60;
static constexpr uint8_t UNIT_ACMEASURE_CURRENT_REG = 0x70;
static constexpr uint8_t UNIT_ACMEASURE_POWER_REG = 0x80;
static constexpr uint8_t UNIT_ACMEASURE_APPARENT_POWER_REG = 0x90;
static constexpr uint8_t UNIT_ACMEASURE_POWER_FACTOR_REG = 0xA0;
static constexpr uint8_t UNIT_ACMEASURE_KWH_REG = 0xB0;
static constexpr uint8_t UNIT_ACMEASURE_GET_READY_REG = 0xFC;
static constexpr uint8_t UNIT_ACMEASURE_FIRMWARE_VERSION_REG = 0xFE;

class M5StackUnitACMeasure final : public i2c::I2CDevice, public PollingComponent {
 public:
  void set_voltage_sensor(sensor::Sensor *value) { this->voltage_sensor_ = value; }
  void set_current_sensor(sensor::Sensor *value) { this->current_sensor_ = value; }
  void set_power_sensor(sensor::Sensor *value) { this->power_sensor_ = value; }
  void set_apparent_power_sensor(sensor::Sensor *value) { this->apparent_power_sensor_ = value; }
  void set_power_factor_sensor(sensor::Sensor *value) { this->power_factor_sensor_ = value; }
  void set_energy_sensor(sensor::Sensor *value) { this->energy_sensor_ = value; }

  void setup() override;
  void dump_config() override;
  void update() override;

 protected:
  sensor::Sensor *voltage_sensor_{nullptr};
  sensor::Sensor *current_sensor_{nullptr};
  sensor::Sensor *power_sensor_{nullptr};
  sensor::Sensor *apparent_power_sensor_{nullptr};
  sensor::Sensor *power_factor_sensor_{nullptr};
  sensor::Sensor *energy_sensor_{nullptr};
  uint8_t firmware_version_{0};
};

}  // namespace esphome::m5stack_unit_acmeasure
