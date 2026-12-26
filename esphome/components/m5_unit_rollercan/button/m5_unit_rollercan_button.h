#pragma once

#include "esphome/components/button/button.h"
#include "esphome/components/m5_unit_rollercan/m5_unit_rollercan.h"
#include "esphome/core/helpers.h"

namespace esphome::m5_unit_rollercan {

class M5UnitRollerCANResetStallButton : public button::Button, public Parented<M5UnitRollerCAN> {
 protected:
  void press_action() override { this->parent_->reset_stall(); }
};

class M5UnitRollerCANRestorePIDButton : public button::Button, public Parented<M5UnitRollerCAN> {
 protected:
  void press_action() override { this->parent_->restore_pid(); }
};

}  // namespace esphome::m5_unit_rollercan
