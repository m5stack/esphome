#pragma once

#include "esphome/components/output/float_output.h"
#include "esphome/core/component.h"
#include "esphome/core/helpers.h"
#include "../m5stack_unit_joystick2.h"

namespace esphome::m5stack_unit_joystick2 {

class M5StackUnitJoystick2Output final : public output::FloatOutput, public Parented<M5StackUnitJoystick2> {
 public:
  void set_channel(RGBChannel channel) { this->channel_ = channel; }

 protected:
  void write_state(float state) override {
    const auto value = static_cast<uint8_t>(clamp(state, 0.0f, 1.0f) * 255.0f);
    this->parent_->status_comm_result(this->parent_->write_rgb_channel(this->channel_, value),
                                      LOG_STR("Writing RGB channel failed"));
  }

  RGBChannel channel_{CHANNEL_R};
};

}  // namespace esphome::m5stack_unit_joystick2
