#pragma once

#include "esphome/components/m5_unit_roller485/m5_unit_roller485.h"
#include "esphome/components/number/number.h"
#include "esphome/core/helpers.h"

namespace esphome::m5_unit_roller485 {

/// A speed, position or current target, or a mode's current limit.
class M5UnitRoller485Number : public number::Number, public Parented<M5UnitRoller485> {
 public:
  explicit M5UnitRoller485Number(uint8_t reg) : reg_(reg) {}

 protected:
  void control(float value) override {
    if (this->parent_->write_target(this->reg_, value))
      this->publish_state(value);
  }

  const uint8_t reg_;
};

class M5UnitRoller485PIDNumber : public number::Number, public Parented<M5UnitRoller485> {
 public:
  explicit M5UnitRoller485PIDNumber(uint8_t reg) : reg_(reg) {}

 protected:
  void control(float value) override { this->parent_->write_pid(this->reg_, value); }

  const uint8_t reg_;
};

}  // namespace esphome::m5_unit_roller485
