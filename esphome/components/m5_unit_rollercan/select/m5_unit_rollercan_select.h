#pragma once

#include "esphome/components/m5_unit_rollercan/m5_unit_rollercan.h"
#include "esphome/components/select/select.h"
#include "esphome/core/helpers.h"

namespace esphome::m5_unit_rollercan {

class M5UnitRollerCANModeSelect : public select::Select, public Parented<M5UnitRollerCAN> {
 protected:
  // The hub publishes the mode once the unit has it
  void control(size_t index) override { this->parent_->write_mode(static_cast<Mode>(index + 1)); }
};

}  // namespace esphome::m5_unit_rollercan
