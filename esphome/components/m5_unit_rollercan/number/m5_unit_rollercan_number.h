#pragma once

#include "esphome/components/m5_unit_rollercan/m5_unit_rollercan.h"
#include "esphome/components/number/number.h"
#include "esphome/core/helpers.h"

namespace esphome::m5_unit_rollercan {

/// A speed, position or current target, or a mode's current limit.
class M5UnitRollerCANNumber : public number::Number, public Parented<M5UnitRollerCAN> {
 public:
  explicit M5UnitRollerCANNumber(uint8_t reg) : reg_(reg) {}

 protected:
  void control(float value) override {
    if (this->parent_->write_target(this->reg_, value))
      this->publish_state(value);
  }

  const uint8_t reg_;
};

class M5UnitRollerCANPIDNumber : public number::Number, public Parented<M5UnitRollerCAN> {
 public:
  explicit M5UnitRollerCANPIDNumber(uint8_t reg) : reg_(reg) {}

 protected:
  void control(float value) override { this->parent_->write_pid(this->reg_, value); }

  const uint8_t reg_;
};

}  // namespace esphome::m5_unit_rollercan
