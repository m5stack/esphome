#pragma once

#include "esphome/components/output/float_output.h"
#include "esphome/core/component.h"
#include "esphome/core/helpers.h"
#include "../m5stack_unit_scroll.h"

namespace esphome::m5stack_unit_scroll {

enum OutputChannel : uint8_t {
  RGB_RED = 0,
  RGB_GREEN = 1,
  RGB_BLUE = 2,
};

class M5StackUnitScrollOutput final : public output::FloatOutput, public Parented<M5StackUnitScroll> {
 public:
  void set_channel(OutputChannel channel) { this->channel_ = channel; }

 protected:
  void write_state(float state) override {
    uint8_t red;
    uint8_t green;
    uint8_t blue;
    if (!this->parent_->read_rgb(&red, &green, &blue)) {
      this->parent_->status_comm_result(false, LOG_STR("Reading RGB state failed"));
      return;
    }

    const auto value = static_cast<uint8_t>(clamp(state, 0.0f, 1.0f) * 255.0f);
    switch (this->channel_) {
      case RGB_RED:
        red = value;
        break;
      case RGB_GREEN:
        green = value;
        break;
      case RGB_BLUE:
        blue = value;
        break;
    }
    this->parent_->status_comm_result(this->parent_->set_rgb(red, green, blue), LOG_STR("Writing RGB state failed"));
  }

  OutputChannel channel_{RGB_RED};
};

}  // namespace esphome::m5stack_unit_scroll
