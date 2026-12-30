#pragma once

#include "esphome/components/light/light_output.h"
#include "esphome/core/helpers.h"
#include "../m5stack_8encoder.h"

namespace esphome::m5stack_8encoder {

class M5Stack8EncoderRGBLight final : public light::LightOutput, public Parented<M5Stack8Encoder> {
 public:
  void set_channel(uint8_t channel) { this->channel_ = channel; }
  light::LightTraits get_traits() override;
  void write_state(light::LightState *state) override;

 protected:
  uint8_t channel_{0};
};

}  // namespace esphome::m5stack_8encoder
