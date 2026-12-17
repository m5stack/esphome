#pragma once

#include "esphome/components/output/float_output.h"
#include "esphome/core/component.h"
#include "esphome/core/helpers.h"
#include "../m5stack_unit_step16.h"

namespace esphome::m5stack_unit_step16 {

enum OutputChannel : uint8_t {
  LED_BRIGHTNESS = 0,
  RGB_BRIGHTNESS = 1,
  RGB_RED = 2,
  RGB_GREEN = 3,
  RGB_BLUE = 4,
};

class M5StackUnitStep16Output final : public output::FloatOutput, public Parented<M5StackUnitStep16> {
 public:
  void set_channel(OutputChannel channel) { this->channel_ = channel; }

 protected:
  void write_state(float state) override {
    const float level = clamp(state, 0.0f, 1.0f);
    bool ok;
    switch (this->channel_) {
      case LED_BRIGHTNESS:
        ok = this->parent_->set_led_config(0xFF) &&
             this->parent_->set_led_brightness(static_cast<uint8_t>(level * 100.0f));
        break;
      case RGB_BRIGHTNESS:
        ok =
            this->parent_->set_rgb_config(1) && this->parent_->set_rgb_brightness(static_cast<uint8_t>(level * 100.0f));
        break;
      case RGB_RED:
      case RGB_GREEN:
      case RGB_BLUE: {
        uint8_t red;
        uint8_t green;
        uint8_t blue;
        if (!this->parent_->read_rgb(&red, &green, &blue)) {
          this->parent_->status_comm_result(false, LOG_STR("Reading RGB value failed"));
          return;
        }
        const auto value = static_cast<uint8_t>(level * 255.0f);
        if (this->channel_ == RGB_RED)
          red = value;
        else if (this->channel_ == RGB_GREEN)
          green = value;
        else
          blue = value;
        ok = this->parent_->set_rgb_config(1) && this->parent_->set_rgb(red, green, blue);
        break;
      }
      default:
        ok = false;
        break;
    }
    this->parent_->status_comm_result(ok, LOG_STR("Writing LED state failed"));
  }

  OutputChannel channel_{LED_BRIGHTNESS};
};

}  // namespace esphome::m5stack_unit_step16
