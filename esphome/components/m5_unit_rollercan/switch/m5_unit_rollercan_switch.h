#pragma once

#include "esphome/components/m5_unit_rollercan/m5_unit_rollercan.h"
#include "esphome/components/switch/switch.h"
#include "esphome/core/helpers.h"

namespace esphome::m5_unit_rollercan {

// The hub publishes the state once the unit has it
class M5UnitRollerCANMotorSwitch : public switch_::Switch, public Parented<M5UnitRollerCAN> {
 protected:
  void write_state(bool state) override { this->parent_->write_motor(state); }
};

class M5UnitRollerCANStallProtectionSwitch : public switch_::Switch, public Parented<M5UnitRollerCAN> {
 protected:
  void write_state(bool state) override { this->parent_->write_stall_protection(state); }
};

}  // namespace esphome::m5_unit_rollercan
