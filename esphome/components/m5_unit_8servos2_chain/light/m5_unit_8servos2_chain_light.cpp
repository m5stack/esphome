#include "m5_unit_8servos2_chain_light.h"

#include <cstring>

#include "esphome/core/log.h"

namespace esphome::m5_unit_8servos2_chain {

ESPHOME_LOG_TAG(TAG, "m5_unit_8servos2_chain.light");

void M5Unit8Servos2Light::setup() {
  this->parent_->request_mode(this->channel_, Servos2Mode::SERVOS2_MODE_RGB);

  RAMAllocator<uint8_t> allocator;
  this->internal_accessor_.channel_colors = light::ChannelColors(0, 1, 2);
  this->internal_accessor_.color_correction = &this->correction_;
  if (!this->internal_accessor_.allocate(allocator, this->num_leds_)) {
    this->mark_failed(LOG_STR("Failed to allocate the LED buffer"));
    return;
  }
  this->accessor_ = &this->internal_accessor_;
}

void M5Unit8Servos2Light::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Stack Unit 8Servos2 Chain Addressable Light:");
  ESP_LOGCONFIG(TAG, "  Channel: %u", this->channel_);
  ESP_LOGCONFIG(TAG, "  LEDs: %u", this->num_leds_);
  ESP_LOGCONFIG(TAG, "  Buffer offset: %u", this->offset_);
}

void M5Unit8Servos2Light::write_state(light::LightState *) {
  if (this->parent_ == nullptr || this->internal_accessor_.color_data == nullptr)
    return;
  this->parent_->request_mode(this->channel_, Servos2Mode::SERVOS2_MODE_RGB);
  this->parent_->set_rgb_buffer(this->channel_, this->offset_, this->num_leds_, this->internal_accessor_.color_data);
}

light::LightTraits M5Unit8Servos2Light::get_traits() {
  auto traits = light::LightTraits();
  traits.set_supported_color_modes({light::ColorMode::RGB});
  return traits;
}

void M5Unit8Servos2Light::clear_effect_data() { this->internal_accessor_.clear_effect_data(this->num_leds_); }

}  // namespace esphome::m5_unit_8servos2_chain
