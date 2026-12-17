#pragma once
#include "../powerhub.h"
#include "esphome/components/light/light_output.h"
namespace esphome::m5_powerhub {
class PowerHubLight : public light::LightOutput, public Parented<PowerHub> {
 public:
  explicit PowerHubLight(uint8_t channel) : channel_(channel) {}
  light::LightTraits get_traits() override {
    light::LightTraits traits;
    traits.set_supported_color_modes({light::ColorMode::RGB});
    return traits;
  }
  void write_state(light::LightState *state) override;

 protected:
  uint8_t channel_;
};
}  // namespace esphome::m5_powerhub
