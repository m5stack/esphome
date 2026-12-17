#include "m5_voice_pyramid_light.h"

#include <cinttypes>
#include <cstring>

#include "esphome/core/hal.h"
#include "esphome/core/log.h"

namespace esphome::m5_voice_pyramid_kit {

ESPHOME_LOG_TAG(TAG, "m5_voice_pyramid_kit.light");

void M5VoicePyramidKitLight::setup() {
  const size_t buffer_size = static_cast<size_t>(this->num_leds_) * 3;
  RAMAllocator<uint8_t> allocator;
  this->internal_accessor_.channel_colors = light::ChannelColors(2, 1, 0);
  this->internal_accessor_.color_correction = &this->correction_;

  this->last_buf_ = allocator.allocate(buffer_size);
  if (!this->internal_accessor_.allocate(allocator, this->num_leds_) || this->last_buf_ == nullptr) {
    this->mark_failed(LOG_STR("Failed to allocate the LED buffers"));
    return;
  }
  this->accessor_ = &this->internal_accessor_;
  std::memset(this->last_buf_, 0, buffer_size);
}

void M5VoicePyramidKitLight::dump_config() {
  ESP_LOGCONFIG(TAG, "M5Stack Voice Pyramid Kit Light:");
  ESP_LOGCONFIG(TAG, "  Channel: %u", this->channel_);
  ESP_LOGCONFIG(TAG, "  LEDs: %" PRId32 " (start %u)", this->num_leds_, this->start_led_);
  ESP_LOGCONFIG(TAG, "  Reverse: %s", YESNO(this->reverse_));
  ESP_LOGCONFIG(TAG, "  Refresh interval: %" PRIu32 " us", this->refresh_interval_us_);
}

light::LightTraits M5VoicePyramidKitLight::get_traits() {
  auto traits = light::LightTraits();
  traits.set_supported_color_modes({light::ColorMode::RGB});
  return traits;
}

void M5VoicePyramidKitLight::write_state(light::LightState *state) {
  const size_t len = static_cast<size_t>(this->num_leds_) * 3;
  uint8_t *buf = this->internal_accessor_.color_data;
  const uint32_t now = micros();

  if (this->refresh_interval_us_ != 0 && this->last_refresh_us_ != 0 &&
      now - this->last_refresh_us_ < this->refresh_interval_us_) {
    this->schedule_show();
    return;
  }
  this->last_refresh_us_ = now;

  if (this->has_written_ && std::memcmp(buf, this->last_buf_, len) == 0) {
    this->mark_shown_();
    return;
  }

  if (!this->parent_->write_channel_rgb(this->channel_, this->start_led_, buf, len, this->reverse_)) {
    this->status_set_warning();
    this->schedule_show();
    return;
  }

  this->status_clear_warning();
  std::memcpy(this->last_buf_, buf, len);
  this->has_written_ = true;
  this->mark_shown_();
}

void M5VoicePyramidKitLight::clear_effect_data() { this->internal_accessor_.clear_effect_data(this->num_leds_); }

}  // namespace esphome::m5_voice_pyramid_kit
