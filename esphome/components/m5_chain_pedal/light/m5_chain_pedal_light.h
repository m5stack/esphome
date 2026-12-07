#pragma once

#include "esphome/components/light/addressable_light.h"
#include "../m5_chain_pedal.h"

namespace esphome::m5_chain_pedal {

/// The pedal's four RGB LEDs, numbered as the pedal numbers them.
class M5ChainPedalLight : public light::AddressableLight, public Parented<M5ChainPedal> {
 public:
  int32_t size() const override { return PEDAL_LED_COUNT; }
  light::LightTraits get_traits() override {
    auto traits = light::LightTraits();
    traits.set_supported_color_modes({light::ColorMode::RGB});
    return traits;
  }
  void write_state(light::LightState *state) override { this->parent_->set_leds(this->buffer_); }
  void clear_effect_data() override {
    for (auto &data : this->effect_data_)
      data = 0;
  }

 protected:
  light::ESPColorView get_view_internal(int32_t index) const override {
    uint8_t *pixel = this->buffer_ + index * 3;
    return {pixel, pixel + 1, pixel + 2, nullptr, this->effect_data_ + index, &this->correction_};
  }

  // get_view_internal() is const but hands out writable views
  mutable uint8_t buffer_[PEDAL_LED_COUNT * 3]{};
  mutable uint8_t effect_data_[PEDAL_LED_COUNT]{};
};

}  // namespace esphome::m5_chain_pedal
