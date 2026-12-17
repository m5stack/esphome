#pragma once

#include "esphome/components/binary_sensor/binary_sensor.h"
#include "esphome/components/i2c/i2c.h"
#include "esphome/components/sensor/sensor.h"
#include "esphome/core/component.h"

namespace esphome::sths34pf80 {

class STHS34PF80Component final : public i2c::I2CDevice, public PollingComponent {
 public:
  void setup() override;
  void dump_config() override;
  void update() override;

  void set_presence_sensor(sensor::Sensor *value) { this->presence_sensor_ = value; }
  void set_motion_sensor(sensor::Sensor *value) { this->motion_sensor_ = value; }
  void set_temperature_sensor(sensor::Sensor *value) { this->temperature_sensor_ = value; }
  void set_pres_flag_sensor(binary_sensor::BinarySensor *value) { this->pres_flag_sensor_ = value; }
  void set_mot_flag_sensor(binary_sensor::BinarySensor *value) { this->mot_flag_sensor_ = value; }
  void set_presence_threshold(uint16_t value) { this->presence_threshold_ = value; }
  void set_motion_threshold(uint16_t value) { this->motion_threshold_ = value; }
  void set_presence_hysteresis(uint8_t value) { this->presence_hysteresis_ = value; }
  void set_motion_hysteresis(uint8_t value) { this->motion_hysteresis_ = value; }
  void set_odr(uint8_t value) { this->odr_ = value; }

 protected:
  bool read_bytes_(uint8_t reg, uint8_t *data, uint8_t len);
  bool write_byte_(uint8_t reg, uint8_t value);
  bool func_cfg_write_(uint8_t embedded_addr, const uint8_t *data, uint8_t len);
  bool read_threshold_(uint8_t embedded_addr, uint16_t *value);
  bool algo_reset_();

  sensor::Sensor *presence_sensor_{nullptr};
  sensor::Sensor *motion_sensor_{nullptr};
  sensor::Sensor *temperature_sensor_{nullptr};
  binary_sensor::BinarySensor *pres_flag_sensor_{nullptr};
  binary_sensor::BinarySensor *mot_flag_sensor_{nullptr};

  uint16_t presence_threshold_{200};
  uint16_t motion_threshold_{200};
  uint8_t presence_hysteresis_{50};
  uint8_t motion_hysteresis_{50};
  uint8_t odr_{8};
};

}  // namespace esphome::sths34pf80
