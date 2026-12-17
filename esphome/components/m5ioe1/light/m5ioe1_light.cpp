#include "m5ioe1_light.h"
#include "esphome/core/log.h"
#include <cstring>

namespace esphome::m5ioe1 {

ESPHOME_LOG_TAG(TAG, "m5ioe1.light");

void M5IOE1AddressableLight::setup() {
  RAMAllocator<uint8_t> allocator;
  this->internal_accessor_.channel_colors = light::ChannelColors(0, 1, 2);
  this->internal_accessor_.color_correction = &this->correction_;
  if (!this->internal_accessor_.allocate(allocator, this->num_leds_)) {
    this->mark_failed(LOG_STR("Failed to allocate the LED buffer"));
    return;
  }
  this->accessor_ = &this->internal_accessor_;

  // Enable LED, refresh RAM datazone
  this->parent_->setup_neopixel(this->num_leds_);
}

void M5IOE1AddressableLight::write_state(light::LightState *state) {
  uint8_t hwbuf[this->num_leds_ * 2];

  uint8_t *src = this->internal_accessor_.color_data;
  uint8_t *dst = hwbuf;

  for (int i = 0; i < num_leds_; i++) {
    uint8_t r = *src++;
    uint8_t g = *src++;
    uint8_t b = *src++;

    uint16_t rgb565 = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3);

    *dst++ = rgb565 & 0xFF;
    *dst++ = (rgb565 >> 8) & 0xFF;
  }

  // Write RAM data
  this->parent_->set_led_color(hwbuf, sizeof(hwbuf));
}

void M5IOE1AddressableLight::clear_effect_data() { this->internal_accessor_.clear_effect_data(this->num_leds_); }

}  // namespace esphome::m5ioe1
