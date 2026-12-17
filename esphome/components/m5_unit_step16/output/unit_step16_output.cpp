#include "unit_step16_output.h"

#include "esphome/core/log.h"

namespace esphome::m5_unit_step16 {

ESPHOME_LOG_TAG(TAG, "unit_step16.output");

void UnitStep16Output::write_state(float state) {
  if (this->parent_ == nullptr) {
    ESP_LOGW(TAG, "Parent is null");
    return;
  }

  ESP_LOGD(TAG, "Channel %d: write_state(%.2f)", this->channel_, state);
  switch (this->channel_) {
    case LED_BRIGHTNESS: {
      uint8_t brightness = static_cast<uint8_t>(state * 100.0f);
      ESP_LOGD(TAG, "Setting LED: config=0xFF, brightness=%d", brightness);
      if (!this->parent_->set_led_config(0xFF)) {
        ESP_LOGW(TAG, "Failed to set LED config");
      }
      if (!this->parent_->set_led_brightness(brightness)) {
        ESP_LOGW(TAG, "Failed to set LED brightness");
      }
      break;
    }
    case RGB_BRIGHTNESS: {
      uint8_t brightness = static_cast<uint8_t>(state * 100.0f);
      ESP_LOGD(TAG, "Setting RGB brightness: config=1, brightness=%d", brightness);
      if (!this->parent_->set_rgb_config(1)) {
        ESP_LOGW(TAG, "Failed to set RGB config");
      }
      if (!this->parent_->set_rgb_brightness(brightness)) {
        ESP_LOGW(TAG, "Failed to set RGB brightness");
      }
      break;
    }
    case RGB_RED:
    case RGB_GREEN:
    case RGB_BLUE: {
      uint8_t value = static_cast<uint8_t>(state * 255.0f);
      if (!this->parent_->set_rgb_config(1)) {
        ESP_LOGW(TAG, "Failed to set RGB config for color");
      }
      uint8_t r, g, b;
      if (!this->parent_->get_rgb(&r, &g, &b)) {
        ESP_LOGW(TAG, "Failed to get current RGB, using defaults");
        r = g = b = 0;
      }
      if (this->channel_ == RGB_RED) {
        r = value;
      } else if (this->channel_ == RGB_GREEN) {
        g = value;
      } else {
        b = value;
      }
      ESP_LOGD(TAG, "Setting RGB color: R=%d, G=%d, B=%d", r, g, b);
      if (!this->parent_->set_rgb(r, g, b)) {
        ESP_LOGW(TAG, "Failed to set RGB color");
      }
      break;
    }
  }
}

}  // namespace esphome::m5_unit_step16
