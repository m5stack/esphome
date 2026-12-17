#pragma once

#include "esphome/components/output/float_output.h"
#include "../m5unit_encoder.h"

namespace esphome {
namespace m5_unit_encoder {

class M5UnitEncoderLedOutput final : public output::FloatOutput {
 public:
  void set_parent(M5UnitEncoder *parent) { parent_ = parent; }
  void set_led_index(uint8_t index) { led_index_ = index; }
  void set_channel(LedColorChannel channel) { channel_ = channel; }

  void write_state(float state) override;

 protected:
  M5UnitEncoder *parent_{nullptr};
  uint8_t led_index_{0};
  LedColorChannel channel_{LED_RED};
};

}  // namespace m5_unit_encoder
}  // namespace esphome
