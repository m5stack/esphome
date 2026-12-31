#pragma once

#include "esphome/components/display/display_buffer.h"
#include "esphome/components/i2c/i2c.h"
#include "esphome/components/switch/switch.h"

namespace esphome::m5stack_tm1680 {

class MatrixDisplay final : public display::DisplayBuffer, public i2c::I2CDevice {
 public:
  void setup() override;
  void update() override;
  void on_shutdown() override;
  void set_level(float level);
  bool set_hex(const std::string &hex);
  void set_power_switch(switch_::Switch *power_switch) { this->power_switch_ = power_switch; }

  display::DisplayType get_display_type() override { return display::DISPLAY_TYPE_BINARY; }
  float get_setup_priority() const override { return setup_priority::HARDWARE + 10; }

 protected:
  bool flush_();
  int get_width_internal() override { return 16; }
  int get_height_internal() override { return 16; }
  void draw_absolute_pixel_internal(int x, int y, Color color) override;

  switch_::Switch *power_switch_{nullptr};
  uint8_t frame_[33]{};  // RAM start address + two bytes per physical row
  uint8_t duty_{0};
};

}  // namespace esphome::m5stack_tm1680
