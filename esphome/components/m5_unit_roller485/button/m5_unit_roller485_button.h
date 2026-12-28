#pragma once

#include "esphome/components/button/button.h"
#include "esphome/components/m5_unit_roller485/m5_unit_roller485.h"
#include "esphome/core/helpers.h"

namespace esphome::m5_unit_roller485 {

class M5UnitRoller485ResetStallButton : public button::Button, public Parented<M5UnitRoller485> {
 protected:
  void press_action() override { this->parent_->reset_stall(); }
};

class M5UnitRoller485RestorePIDButton : public button::Button, public Parented<M5UnitRoller485> {
 protected:
  void press_action() override { this->parent_->restore_pid(); }
};

}  // namespace esphome::m5_unit_roller485
