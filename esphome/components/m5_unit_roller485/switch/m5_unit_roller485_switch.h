#pragma once

#include "esphome/components/m5_unit_roller485/m5_unit_roller485.h"
#include "esphome/components/switch/switch.h"
#include "esphome/core/helpers.h"

namespace esphome::m5_unit_roller485 {

// The hub publishes the state once the unit has it
class M5UnitRoller485MotorSwitch : public switch_::Switch, public Parented<M5UnitRoller485> {
 protected:
  void write_state(bool state) override { this->parent_->write_motor(state); }
};

class M5UnitRoller485StallProtectionSwitch : public switch_::Switch, public Parented<M5UnitRoller485> {
 protected:
  void write_state(bool state) override { this->parent_->write_stall_protection(state); }
};

}  // namespace esphome::m5_unit_roller485
