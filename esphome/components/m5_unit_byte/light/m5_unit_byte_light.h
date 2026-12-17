#pragma once

#include <cmath>

#include "esphome/components/light/light_output.h"
#include "esphome/components/light/light_state.h"
#include "esphome/components/m5_unit_byte/m5_unit_byte.h"
#include "esphome/core/helpers.h"

namespace esphome::m5_unit_byte {

class M5UnitByteLight : public light::LightOutput, public Parented<M5UnitByte> {
 public:
  /// `led` is 0 to 7 for the LED by that channel, or INDICATOR_LED.
  explicit M5UnitByteLight(uint8_t led) : led_(led) {}

  light::LightTraits get_traits() override {
    auto traits = light::LightTraits();
    traits.set_supported_color_modes({light::ColorMode::RGB});
    return traits;
  }

  void write_state(light::LightState *state) override {
    float red, green, blue;
    state->current_values_as_rgb(&red, &green, &blue);
    this->parent_->set_led(this->led_, to_byte(red), to_byte(green), to_byte(blue));
  }

 protected:
  static uint8_t to_byte(float value) { return static_cast<uint8_t>(lroundf(value * 255.0f)); }

  uint8_t led_;
};

}  // namespace esphome::m5_unit_byte
