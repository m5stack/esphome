#include "early_init.h"
#include "esphome/core/log.h"
#include "esphome/core/hal.h"

#include <cinttypes>

namespace esphome {
namespace early_init {

ESPHOME_LOG_TAG(TAG, "early_init");

float EarlyInitComponent::get_setup_priority() const { return setup_priority::BUS + 1.0f; }

void EarlyInitComponent::setup() {
  ESP_LOGI(TAG, "Running early initialization");

  for (auto &cfg : this->pins_) {
    if (cfg.pin == nullptr)
      continue;
    cfg.pin->setup();
    cfg.pin->digital_write(cfg.level);
    ESP_LOGI(TAG, "Set early GPIO to %s", LOG_STR_ARG(cfg.level ? LOG_STR("HIGH") : LOG_STR("LOW")));
  }

  if (this->delay_ms_ > 0) {
    ESP_LOGI(TAG, "Delaying %" PRIu32 " ms", this->delay_ms_);
    delay(this->delay_ms_);
  }
}

}  // namespace early_init
}  // namespace esphome
