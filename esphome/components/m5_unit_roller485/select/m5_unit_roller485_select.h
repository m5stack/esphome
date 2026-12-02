#pragma once

#include "esphome/components/m5_unit_roller485/m5_unit_roller485.h"
#include "esphome/components/select/select.h"
#include "esphome/core/helpers.h"

namespace esphome::m5_unit_roller485 {

class M5UnitRoller485ModeSelect : public select::Select, public Parented<M5UnitRoller485> {
 protected:
  // The hub publishes the mode once the unit has it
  void control(size_t index) override { this->parent_->write_mode(static_cast<Mode>(index + 1)); }
};

}  // namespace esphome::m5_unit_roller485
