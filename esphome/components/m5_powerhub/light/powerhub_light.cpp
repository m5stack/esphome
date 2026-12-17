#include "powerhub_light.h"
#include "esphome/components/light/light_state.h"
namespace esphome::m5_powerhub {
void PowerHubLight::write_state(light::LightState *state) {
  if (this->parent_->is_failed())
    return;
  float r, g, b;
  state->current_values_as_rgb(&r, &g, &b);
  // Separate intensity from the gamma-corrected RGB values to avoid applying brightness twice.
  float peak = std::max({r, g, b});
  uint8_t brightness = lroundf(peak * 100);
  if (brightness != 0) {
    uint8_t bgr[] = {static_cast<uint8_t>(lroundf(255 * b / peak)), static_cast<uint8_t>(lroundf(255 * g / peak)),
                     static_cast<uint8_t>(lroundf(255 * r / peak))};
    if (!this->parent_->status_comm_check(this->parent_->write_bytes(0x60 + 4 * this->channel_, bgr, 3)))
      return;
  }
  this->parent_->set_byte(0x80 + this->channel_, brightness);
}
}  // namespace esphome::m5_powerhub
