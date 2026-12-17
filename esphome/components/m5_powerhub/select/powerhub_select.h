#pragma once
#include "../powerhub.h"
namespace esphome::m5_powerhub {
class USBModeSelect : public select::Select, public Parented<PowerHub> {
 protected:
  void control(size_t index) override {
    if (index < 3 && this->parent_->set_byte(0x10, index))
      this->publish_state(index);
  }
};
}  // namespace esphome::m5_powerhub
