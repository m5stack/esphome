#include "unit_scroll_output.h"

#include "esphome/core/log.h"

namespace esphome::m5_unit_scroll {

ESPHOME_LOG_TAG(TAG, "unit_scroll.output");

void UnitScrollOutput::write_state(float state) {
  if (this->parent_ == nullptr) {
    ESP_LOGW(TAG, "Parent is null");
    return;
  }

  uint8_t value = static_cast<uint8_t>(state * 255.0f);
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
}

}  // namespace esphome::m5_unit_scroll
