#include "mlx90640.h"

#include <algorithm>
#include <cmath>

#include "esphome/core/application.h"
#include "esphome/core/hal.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::mlx90640 {

ESPHOME_LOG_TAG(TAG, "mlx90640");

static constexpr uint16_t REG_RAM = 0x0400;
static constexpr uint16_t REG_EEPROM = 0x2400;
static constexpr uint16_t REG_STATUS = 0x8000;
static constexpr uint16_t REG_CONTROL = 0x800D;
static constexpr uint16_t STATUS_SUBPAGE = 0x0001;
static constexpr uint16_t STATUS_NEW_DATA = 0x0008;
/// Clears the new data flag and leaves overwriting enabled, as the reference driver does.
static constexpr uint16_t STATUS_CLEAR = 0x0030;
static constexpr uint16_t CONTROL_REFRESH_SHIFT = 7;
static constexpr uint16_t CONTROL_REFRESH_MASK = 0x07 << CONTROL_REFRESH_SHIFT;
/// Words per transfer: 64 bytes take about 1.5 ms at 400 kHz.
static constexpr uint16_t PIECE_WORDS = 32;
/// A loop pass starts no new piece after this long, so it may overrun by one piece; a subpage takes about 4 passes at
/// 400 kHz.
static constexpr uint32_t READ_BUDGET_MS = 10;
/// The reference driver's reflected temperature for a sensor in open air: 8 °C below the sensor's own.
static constexpr float REFLECTED_BELOW_AMBIENT = 8.0f;

/// Anchors of the thermal palette, evenly spaced from cool to warm, as R, G, B.
static constexpr uint8_t PALETTE_ANCHORS = 6;
static const uint8_t PALETTE[PALETTE_ANCHORS][3] PROGMEM = {
    {0, 0, 0}, {32, 0, 140}, {204, 0, 119}, {255, 108, 0}, {255, 200, 0}, {255, 255, 255},
};

uint32_t thermal_color(float fraction) {
  fraction = std::isnan(fraction) ? 0.0f : clamp(fraction, 0.0f, 1.0f);
  const float position = fraction * (PALETTE_ANCHORS - 1);
  const uint8_t low = std::min<uint8_t>(static_cast<uint8_t>(position), PALETTE_ANCHORS - 2);
  const float weight = position - low;
  uint32_t color = 0;
  for (uint8_t channel = 0; channel < 3; channel++) {
    const float from = progmem_read_byte(&PALETTE[low][channel]);
    const float to = progmem_read_byte(&PALETTE[low + 1][channel]);
    color = (color << 8) | static_cast<uint8_t>(std::lround(from + (to - from) * weight));
  }
  return color;
}

void MLX90640Component::setup() {
  // The EEPROM is only needed here, so it borrows the subpage buffer.
  if (!this->read_words_(REG_EEPROM, this->frame_.data(), EEPROM_WORDS)) {
    this->mark_failed(LOG_STR(ESP_LOG_MSG_COMM_FAIL));
    return;
  }
  const CalibrationResult result = this->calibration_.load(this->frame_.data());
  if (result != CalibrationResult::CALIBRATION_RESULT_OK) {
    ESP_LOGW(TAG, "%u bad pixels%s; they may show wrong temperatures", this->calibration_.bad_pixel_count(),
             result == CalibrationResult::CALIBRATION_RESULT_ADJACENT_BAD_PIXELS ? LOG_STR_LITERAL(", some adjacent")
                                                                                 : LOG_STR_LITERAL(""));
  }

  uint16_t control;
  if (!this->read_words_(REG_CONTROL, &control, 1)) {
    this->mark_failed(LOG_STR(ESP_LOG_MSG_COMM_FAIL));
    return;
  }
  control &= ~CONTROL_REFRESH_MASK;
  control |= static_cast<uint16_t>(this->refresh_rate_) << CONTROL_REFRESH_SHIFT;
  // The sensor reads best in the mode it was calibrated in, which is chess mode for every unit seen so far.
  if (this->calibration_.calibrated_in_chess_mode()) {
    control |= CONTROL_CHESS_MODE;
  } else {
    control &= ~CONTROL_CHESS_MODE;
  }
  if (!this->write_word_(REG_CONTROL, control)) {
    this->mark_failed(LOG_STR(ESP_LOG_MSG_COMM_FAIL));
    return;
  }
  this->control_ = control;
}

void MLX90640Component::loop() {
  switch (this->state_) {
    case ReadState::READ_STATE_WAITING:
      this->poll_status_();
      break;
    case ReadState::READ_STATE_READING:
      this->read_piece_();
      break;
    case ReadState::READ_STATE_CALCULATING:
      this->calculate_();
      break;
  }
}

void MLX90640Component::poll_status_() {
  // A subpage takes 2 s at the slowest rate and 125 ms at the fastest; polling at a quarter of that leaves the rest
  // of the subpage for reading it.
  const uint32_t subpage_ms = 2000 >> static_cast<uint8_t>(this->refresh_rate_);
  const uint32_t now = App.get_loop_component_start_time();
  if (now - this->last_status_poll_ < subpage_ms / 4)
    return;
  this->last_status_poll_ = now;

  uint16_t status;
  if (!this->read_words_(REG_STATUS, &status, 1)) {
    this->lost_(LOG_STR("status"));
    return;
  }
  if ((status & STATUS_NEW_DATA) == 0)
    return;
  if (!this->write_word_(REG_STATUS, STATUS_CLEAR)) {
    this->lost_(LOG_STR("status"));
    return;
  }
  this->frame_[FRAME_CONTROL] = this->control_;
  this->frame_[FRAME_SUBPAGE] = status & STATUS_SUBPAGE;
  this->words_read_ = 0;
  this->state_ = ReadState::READ_STATE_READING;
  this->read_piece_();
}

void MLX90640Component::read_piece_() {
  const uint32_t start = millis();
  while (this->words_read_ < RAM_WORDS && millis() - start < READ_BUDGET_MS) {
    const uint16_t words = std::min<uint16_t>(PIECE_WORDS, RAM_WORDS - this->words_read_);
    if (!this->read_words_(REG_RAM + this->words_read_, this->frame_.data() + this->words_read_, words)) {
      this->lost_(LOG_STR("image"));
      return;
    }
    this->words_read_ += words;
  }
  if (this->words_read_ < RAM_WORDS)
    return;

  // With overwriting enabled, a subpage that finished during the read has replaced part of it.
  uint16_t status;
  if (!this->read_words_(REG_STATUS, &status, 1)) {
    this->lost_(LOG_STR("status"));
    return;
  }
  this->state_ = ReadState::READ_STATE_WAITING;
  if ((status & STATUS_NEW_DATA) != 0) {
    ESP_LOGV(TAG, "Subpage %u overwritten while reading", this->frame_[FRAME_SUBPAGE]);
    return;
  }
  if (!subpage_complete(this->frame_.data())) {
    ESP_LOGV(TAG, "Subpage %u incomplete", this->frame_[FRAME_SUBPAGE]);
    return;
  }
  this->state_ = ReadState::READ_STATE_CALCULATING;
}

void MLX90640Component::calculate_() {
  this->state_ = ReadState::READ_STATE_WAITING;
  const float ambient = this->calibration_.ambient(this->frame_.data());
  this->calibration_.calculate(this->frame_.data(), this->emissivity_, ambient - REFLECTED_BELOW_AMBIENT,
                               this->working_.data());
  this->ambient_temperature_ = ambient;
  this->subpages_seen_ |= 1 << this->frame_[FRAME_SUBPAGE];
  if (this->subpages_seen_ == 0x03)
    this->finish_image_();
}

void MLX90640Component::finish_image_() {
  this->subpages_seen_ = 0;
  this->temperatures_ = this->working_;
  this->calibration_.correct_bad_pixels(this->temperatures_.data(), (this->control_ & CONTROL_CHESS_MODE) != 0);
  const auto [min, max] = std::minmax_element(this->temperatures_.begin(), this->temperatures_.end());
  float sum = 0;
  for (float temperature : this->temperatures_)
    sum += temperature;
  this->min_temperature_ = *min;
  this->max_temperature_ = *max;
  this->average_temperature_ = sum / PIXELS;
  this->image_count_++;
  this->status_clear_warning();
}

void MLX90640Component::update() {
  if (this->image_count_ == this->published_image_count_)
    return;
  this->published_image_count_ = this->image_count_;
#ifdef USE_SENSOR
  if (this->min_temperature_sensor_ != nullptr)
    this->min_temperature_sensor_->publish_state(this->min_temperature_);
  if (this->max_temperature_sensor_ != nullptr)
    this->max_temperature_sensor_->publish_state(this->max_temperature_);
  if (this->average_temperature_sensor_ != nullptr)
    this->average_temperature_sensor_->publish_state(this->average_temperature_);
  if (this->ambient_temperature_sensor_ != nullptr)
    this->ambient_temperature_sensor_->publish_state(this->ambient_temperature_);
#endif
}

void MLX90640Component::lost_(const LogString *step) {
  ESP_LOGV(TAG, "Reading the %s failed", LOG_STR_ARG(step));
  this->status_set_warning(LOG_STR(ESP_LOG_MSG_COMM_FAIL));
  this->state_ = ReadState::READ_STATE_WAITING;
  this->subpages_seen_ = 0;
}

bool MLX90640Component::read_words_(uint16_t reg, uint16_t *out, size_t words) {
  auto *bytes = reinterpret_cast<uint8_t *>(out);
  if (this->read_register16(reg, bytes, words * 2) != i2c::ERROR_OK)
    return false;
  for (size_t i = 0; i < words; i++)
    out[i] = encode_uint16(bytes[2 * i], bytes[2 * i + 1]);
  return true;
}

bool MLX90640Component::write_word_(uint16_t reg, uint16_t value) {
  const uint8_t data[2] = {static_cast<uint8_t>(value >> 8), static_cast<uint8_t>(value)};
  return this->write_register16(reg, data, 2) == i2c::ERROR_OK;
}

void MLX90640Component::dump_config() {
  ESP_LOGCONFIG(TAG,
                "MLX90640:\n"
                "  Refresh rate: %.1f Hz per subpage\n"
                "  Emissivity: %.2f\n"
                "  Calibrated in chess mode: %s\n"
                "  Bad pixels: %u",
                std::ldexp(0.5f, static_cast<uint8_t>(this->refresh_rate_)), this->emissivity_,
                YESNO(this->calibration_.calibrated_in_chess_mode()), this->calibration_.bad_pixel_count());
  LOG_I2C_DEVICE(this);
  LOG_UPDATE_INTERVAL(this);
#ifdef USE_SENSOR
  LOG_SENSOR("  ", "Min temperature", this->min_temperature_sensor_);
  LOG_SENSOR("  ", "Max temperature", this->max_temperature_sensor_);
  LOG_SENSOR("  ", "Average temperature", this->average_temperature_sensor_);
  LOG_SENSOR("  ", "Ambient temperature", this->ambient_temperature_sensor_);
#endif
}

}  // namespace esphome::mlx90640
