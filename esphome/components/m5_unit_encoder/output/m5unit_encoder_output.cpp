#include "m5unit_encoder_output.h"

#include "esphome/core/log.h"

namespace esphome::m5_unit_encoder {

ESPHOME_LOG_TAG(TAG, "m5unit_encoder.output");

void M5UnitEncoderLedOutput::write_state(float state) {
  if (this->parent_ == nullptr) {
    ESP_LOGW(TAG, "Parent is null");
    return;
  }
  this->parent_->set_led_channel(this->led_index_, this->channel_, state);
}

}  // namespace esphome::m5_unit_encoder
