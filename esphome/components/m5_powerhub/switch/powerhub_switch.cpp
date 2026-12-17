#include "powerhub_switch.h"
namespace esphome::m5_powerhub {
void PowerSwitch::setup() {
  auto initial = this->get_initial_state_with_restore_mode();
  if (initial.has_value()) {
    if (*initial)
      this->turn_on();
    else
      this->turn_off();
  }
}
void PowerSwitch::write_state(bool state) {
  if (this->parent_->set_byte(this->reg_, state))
    this->publish_state(state);
}
}  // namespace esphome::m5_powerhub
