#include "m5stack_8encoder_light.h"
#include "esphome/core/log.h"

namespace esphome::m5stack_8encoder {

ESPHOME_LOG_TAG(TAG, "m5stack_8encoder.light");

static constexpr uint8_t M5STACK_8ENCODER_REGISTER_RGB = 0x70;

light::LightTraits M5Stack8EncoderRGBLight::get_traits() {
  light::LightTraits traits;
  traits.set_supported_color_modes({light::ColorMode::RGB});
  return traits;
}

void M5Stack8EncoderRGBLight::write_state(light::LightState *state) {
  float red, green, blue;
  state->current_values_as_rgb(&red, &green, &blue);
  const uint8_t data[3] = {
      static_cast<uint8_t>(red * 255.0f),
      static_cast<uint8_t>(green * 255.0f),
      static_cast<uint8_t>(blue * 255.0f),
  };
  if (this->parent_->write_register(M5STACK_8ENCODER_REGISTER_RGB + (this->channel_ - 1) * 3, data, sizeof(data)) !=
      i2c::ERROR_OK) {
    ESP_LOGW(TAG, "Failed to write RGB light channel %u", this->channel_);
  }
}

}  // namespace esphome::m5stack_8encoder
