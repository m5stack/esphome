#pragma once

#include "esphome/components/output/float_output.h"
#include "esphome/core/component.h"
#include "../m5stack_unit_encoder.h"

namespace esphome::m5stack_unit_encoder {

class M5StackUnitEncoderLedOutput final : public output::FloatOutput, public Parented<M5StackUnitEncoder> {
 public:
  void set_led_index(uint8_t led_index) { this->led_index_ = led_index; }
  void set_channel(LedColorChannel channel) { this->channel_ = channel; }

 protected:
  void write_state(float state) override {
    this->parent_->status_comm_result(this->parent_->set_led_channel(this->led_index_, this->channel_, state));
  }

  uint8_t led_index_{0};
  LedColorChannel channel_{LED_RED};
};

}  // namespace esphome::m5stack_unit_encoder
