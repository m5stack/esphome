#include "matrix_display.h"

#include "esphome/core/helpers.h"
#include <algorithm>
#include <cstring>

namespace esphome::m5stack_tm1680 {

void MatrixDisplay::setup() {
  // A plain monochrome lamp until a frame is supplied. Power stays off at boot.
  memset(this->frame_ + 1, 0xFF, 32);
}

void MatrixDisplay::draw_absolute_pixel_internal(int x, int y, Color color) {
  if (x < 0 || x >= 16 || y < 0 || y >= 16)
    return;
  uint8_t &byte = this->frame_[1 + y * 2 + x / 8];
  const uint8_t mask = 1U << ((x & 7) ^ 4);  // TM1680 interchanges the two nibbles
  if (color.is_on())
    byte |= mask;
  else
    byte &= ~mask;
}

bool MatrixDisplay::set_hex(const std::string &hex) {
  // Validate the entire row-major, MSB-first frame before changing any pixels.
  uint8_t frame[32];
  if (hex.size() != 2 * sizeof(frame) || !parse_hex(hex, frame, sizeof(frame)))
    return false;
  for (int i = 0; i < 256; ++i) {
    auto color = (frame[i / 8] & (0x80 >> (i % 8))) ? display::COLOR_ON : display::COLOR_OFF;
    this->draw_pixel_at(i % 16, i / 16, color);
  }
  return this->flush_();
}

bool MatrixDisplay::flush_() {
  if (this->is_failed())
    return false;
  if (!this->duty_)
    return true;
  if (this->write(this->frame_, sizeof(this->frame_)) != i2c::ERROR_OK) {
    this->status_set_warning(LOG_STR("TM1680 frame write failed"));
    return false;
  }
  this->status_clear_warning();
  return true;
}

void MatrixDisplay::update() {
  this->do_update_();  // ESPHome display lambda / pages
  this->flush_();
}

void MatrixDisplay::set_level(float level) {
  const auto duty = uint8_t(std::clamp(int(ceilf(level * 16)), 0, 16));
  if (this->is_failed() || (duty == this->duty_ && !this->status_has_warning()))
    return;
  if (!duty) {
    const uint8_t off[] = {0x82, 0x80};
    if (this->duty_)
      this->write(off, sizeof(off));
    if (this->power_switch_ != nullptr)
      this->power_switch_->turn_off();
    this->duty_ = 0;
    this->status_clear_warning();
    return;
  }
  const bool cold = this->duty_ == 0;
  if (cold) {
    if (this->power_switch_ != nullptr)
      this->power_switch_->turn_on();
    delay(20);  // TM1680 rail settling time used by M5GFX
  }
  // Write-only device. Keep LEDs blank while replacing RAM on a cold start.
  const uint8_t init[] = {0x80, 0xA4, 0x98, 0x81, 0x82};
  const uint8_t pwm[] = {uint8_t(0xB0 + duty - 1), 0x83};
  this->duty_ = duty;
  if ((cold && (this->write(init, sizeof(init)) != i2c::ERROR_OK || !this->flush_())) ||
      this->write(pwm, sizeof(pwm)) != i2c::ERROR_OK) {
    if (this->power_switch_ != nullptr)
      this->power_switch_->turn_off();
    this->duty_ = 0;
    this->status_set_warning(LOG_STR("TM1680 command failed"));
    return;
  }
  this->status_clear_warning();
}

void MatrixDisplay::on_shutdown() {
  if (this->power_switch_ != nullptr)
    this->power_switch_->turn_off();
}

}  // namespace esphome::m5stack_tm1680
