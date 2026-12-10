// Calibration maths ported from the Melexis MLX90640 reference driver:
// https://github.com/melexis/mlx90640-library, Copyright (C) 2017 Melexis N.V., Apache License 2.0.

#include "mlx90640_calibration.h"

#include <algorithm>
#include <cmath>

#include "esphome/core/helpers.h"

namespace esphome::mlx90640 {

static constexpr float SCALE_ALPHA = 0.000001f;
static constexpr float KELVIN = 273.15f;
/// Rescaling a table to fit its integer type stops here even if every value is zero.
static constexpr uint8_t MAX_TABLE_SCALE = 40;

static uint8_t nibble(uint16_t value, uint8_t index) { return (value >> (4 * index)) & 0x0F; }
static float pow2(int exponent) { return std::ldexp(1.0f, exponent); }
/// The EEPROM stores kta and kv per combination of odd and even row and column.
static uint8_t split_of(uint16_t pixel) { return 2 * ((pixel / COLUMNS) % 2) + pixel % 2; }
static float fourth_root(float value) { return std::sqrt(std::sqrt(value)); }

/// The power of two that brings the largest magnitude in a table to at least @p limit.
template<typename F> static uint8_t table_scale(F value_of, float limit) {
  float largest = 0;
  for (uint16_t pixel = 0; pixel < PIXELS; pixel++)
    largest = std::max(largest, std::fabs(value_of(pixel)));
  uint8_t scale = 0;
  while (largest < limit && scale < MAX_TABLE_SCALE) {
    largest *= 2;
    scale++;
  }
  return scale;
}

bool subpage_complete(const uint16_t *frame) {
  static constexpr uint16_t UNWRITTEN = 0x7FFF;
  // Auxiliary words the reference driver checks, as [first, last) offsets after the pixels.
  static constexpr uint8_t AUX_CHECKED[][2] = {{0, 1}, {8, 19}, {20, 23}, {24, 33}, {40, 51}, {52, 55}, {56, 64}};
  for (const auto &range : AUX_CHECKED) {
    for (uint8_t word = range[0]; word < range[1]; word++) {
      if (frame[PIXELS + word] == UNWRITTEN)
        return false;
    }
  }
  for (uint8_t row = 0; row < ROWS; row++) {
    if (frame[row * COLUMNS] == UNWRITTEN && row % 2 == frame[FRAME_SUBPAGE])
      return false;
  }
  return true;
}

CalibrationResult Calibration::load(const uint16_t *eeprom) {
  this->k_vdd_ = 32 * static_cast<int8_t>(eeprom[51] >> 8);
  this->vdd_25_ = (static_cast<int16_t>(eeprom[51] & 0xFF) - 256) * 32 - 8192;

  this->kv_ptat_ = sign_extend<6>(eeprom[50] >> 10) / 4096.0f;
  this->kt_ptat_ = sign_extend<10>(eeprom[50]) / 8.0f;
  this->v_ptat_25_ = eeprom[49];
  this->alpha_ptat_ = nibble(eeprom[16], 3) / 4.0f + 8.0f;

  this->gain_ = static_cast<int16_t>(eeprom[48]);
  this->tgc_ = static_cast<int8_t>(eeprom[60] & 0xFF) / 32.0f;
  this->resolution_ = (eeprom[56] >> 12) & 0x03;
  this->ks_ta_ = static_cast<int8_t>(eeprom[60] >> 8) / 8192.0f;

  const int16_t step = ((eeprom[63] >> 12) & 0x03) * 10;
  this->ct_[0] = -40;
  this->ct_[1] = 0;
  this->ct_[2] = nibble(eeprom[63], 1) * step;
  this->ct_[3] = this->ct_[2] + nibble(eeprom[63], 2) * step;
  const float ks_to_scale = pow2(nibble(eeprom[63], 0) + 8);
  this->ks_to_[0] = static_cast<int8_t>(eeprom[61] & 0xFF) / ks_to_scale;
  this->ks_to_[1] = static_cast<int8_t>(eeprom[61] >> 8) / ks_to_scale;
  this->ks_to_[2] = static_cast<int8_t>(eeprom[62] & 0xFF) / ks_to_scale;
  this->ks_to_[3] = static_cast<int8_t>(eeprom[62] >> 8) / ks_to_scale;

  // Compensation pixels, needed by the alpha table below.
  this->cp_offset_[0] = sign_extend<10>(eeprom[58]);
  this->cp_offset_[1] = sign_extend<6>(eeprom[58] >> 10) + this->cp_offset_[0];
  this->cp_alpha_[0] = sign_extend<10>(eeprom[57]) / pow2(nibble(eeprom[32], 3) + 27);
  this->cp_alpha_[1] = (1 + sign_extend<6>(eeprom[57] >> 10) / 128.0f) * this->cp_alpha_[0];
  this->cp_kta_ = static_cast<int8_t>(eeprom[59] & 0xFF) / pow2(nibble(eeprom[56], 1) + 8);
  this->cp_kv_ = static_cast<int8_t>(eeprom[59] >> 8) / pow2(nibble(eeprom[56], 2));

  this->load_alpha_(eeprom);
  this->load_offset_(eeprom);
  this->load_kta_(eeprom);

  const uint8_t kv_scale = nibble(eeprom[56], 2);
  this->kv_[0] = sign_extend<4>(nibble(eeprom[52], 3)) / pow2(kv_scale);
  this->kv_[1] = sign_extend<4>(nibble(eeprom[52], 1)) / pow2(kv_scale);
  this->kv_[2] = sign_extend<4>(nibble(eeprom[52], 2)) / pow2(kv_scale);
  this->kv_[3] = sign_extend<4>(nibble(eeprom[52], 0)) / pow2(kv_scale);

  this->calibrated_in_chess_mode_ = (eeprom[10] & 0x0800) == 0;
  this->il_chess_[0] = sign_extend<6>(eeprom[53]) / 16.0f;
  this->il_chess_[1] = sign_extend<5>(eeprom[53] >> 6) / 2.0f;
  this->il_chess_[2] = sign_extend<5>(eeprom[53] >> 11) / 8.0f;

  return this->load_bad_pixels_(eeprom);
}

void Calibration::load_alpha_(const uint16_t *eeprom) {
  const uint8_t rem_scale = nibble(eeprom[32], 0);
  const uint8_t column_scale = nibble(eeprom[32], 1);
  const uint8_t row_scale = nibble(eeprom[32], 2);
  const float scale = pow2(nibble(eeprom[32], 3) + 30);
  const int32_t reference = eeprom[33];
  const float cp_correction = this->tgc_ * (this->cp_alpha_[0] + this->cp_alpha_[1]) / 2;
  auto alpha_of = [&](uint16_t pixel) {
    const uint8_t row = pixel / COLUMNS;
    const uint8_t column = pixel % COLUMNS;
    const int32_t row_part = sign_extend<4>(nibble(eeprom[34 + row / 4], row % 4)) * (1 << row_scale);
    const int32_t column_part = sign_extend<4>(nibble(eeprom[40 + column / 4], column % 4)) * (1 << column_scale);
    const int32_t own_part = sign_extend<6>(eeprom[64 + pixel] >> 4) * (1 << rem_scale);
    const float alpha = (reference + row_part + column_part + own_part) / scale - cp_correction;
    return SCALE_ALPHA / alpha;
  };
  this->alpha_scale_ = table_scale(alpha_of, 32767.4f);
  const float factor = pow2(this->alpha_scale_);
  for (uint16_t pixel = 0; pixel < PIXELS; pixel++)
    this->alpha_[pixel] = static_cast<uint16_t>(std::lround(alpha_of(pixel) * factor));
}

void Calibration::load_offset_(const uint16_t *eeprom) {
  const uint8_t rem_scale = nibble(eeprom[16], 0);
  const uint8_t column_scale = nibble(eeprom[16], 1);
  const uint8_t row_scale = nibble(eeprom[16], 2);
  const int16_t reference = static_cast<int16_t>(eeprom[17]);
  for (uint16_t pixel = 0; pixel < PIXELS; pixel++) {
    const uint8_t row = pixel / COLUMNS;
    const uint8_t column = pixel % COLUMNS;
    const int32_t row_part = sign_extend<4>(nibble(eeprom[18 + row / 4], row % 4)) * (1 << row_scale);
    const int32_t column_part = sign_extend<4>(nibble(eeprom[24 + column / 4], column % 4)) * (1 << column_scale);
    const int32_t own_part = sign_extend<6>(eeprom[64 + pixel] >> 10) * (1 << rem_scale);
    this->offset_[pixel] = static_cast<int16_t>(reference + row_part + column_part + own_part);
  }
}

void Calibration::load_kta_(const uint16_t *eeprom) {
  const std::array<int8_t, 4> average = {
      static_cast<int8_t>(eeprom[54] >> 8),
      static_cast<int8_t>(eeprom[55] >> 8),
      static_cast<int8_t>(eeprom[54] & 0xFF),
      static_cast<int8_t>(eeprom[55] & 0xFF),
  };
  const float scale = pow2(nibble(eeprom[56], 1) + 8);
  const uint8_t own_scale = nibble(eeprom[56], 0);
  auto kta_of = [&](uint16_t pixel) {
    const int32_t own_part = sign_extend<3>(eeprom[64 + pixel] >> 1) * (1 << own_scale);
    return (average[split_of(pixel)] + own_part) / scale;
  };
  this->kta_scale_ = table_scale(kta_of, 63.4f);
  const float factor = pow2(this->kta_scale_);
  for (uint16_t pixel = 0; pixel < PIXELS; pixel++) {
    this->kta_[pixel] = static_cast<int8_t>(std::lround(kta_of(pixel) * factor));
  }
}

static bool adjacent(uint16_t first, uint16_t second) {
  const int row_distance = first / COLUMNS - second / COLUMNS;
  const int column_distance = first % COLUMNS - second % COLUMNS;
  return row_distance > -2 && row_distance < 2 && column_distance > -2 && column_distance < 2;
}

CalibrationResult Calibration::load_bad_pixels_(const uint16_t *eeprom) {
  this->broken_pixels_.fill(NO_PIXEL);
  this->outlier_pixels_.fill(NO_PIXEL);
  uint8_t broken = 0;
  uint8_t outliers = 0;
  for (uint16_t pixel = 0; pixel < PIXELS && broken < MAX_BAD_PIXELS && outliers < MAX_BAD_PIXELS; pixel++) {
    if (eeprom[64 + pixel] == 0) {
      this->broken_pixels_[broken++] = pixel;
    } else if ((eeprom[64 + pixel] & 0x0001) != 0) {
      this->outlier_pixels_[outliers++] = pixel;
    }
  }
  if (broken + outliers > MAX_BAD_PIXELS - 1)
    return CalibrationResult::CALIBRATION_RESULT_TOO_MANY_BAD_PIXELS;

  std::array<uint16_t, MAX_BAD_PIXELS> bad{};
  uint8_t count = 0;
  for (uint8_t i = 0; i < broken; i++)
    bad[count++] = this->broken_pixels_[i];
  for (uint8_t i = 0; i < outliers; i++)
    bad[count++] = this->outlier_pixels_[i];
  for (uint8_t i = 0; i < count; i++) {
    for (uint8_t j = i + 1; j < count; j++) {
      if (adjacent(bad[i], bad[j]))
        return CalibrationResult::CALIBRATION_RESULT_ADJACENT_BAD_PIXELS;
    }
  }
  return CalibrationResult::CALIBRATION_RESULT_OK;
}

uint8_t Calibration::bad_pixel_count() const {
  uint8_t count = 0;
  for (uint8_t i = 0; i < MAX_BAD_PIXELS; i++)
    count += (this->broken_pixels_[i] != NO_PIXEL) + (this->outlier_pixels_[i] != NO_PIXEL);
  return count;
}

bool Calibration::is_bad_(uint16_t pixel) const {
  return std::find(this->broken_pixels_.begin(), this->broken_pixels_.end(), pixel) != this->broken_pixels_.end() ||
         std::find(this->outlier_pixels_.begin(), this->outlier_pixels_.end(), pixel) != this->outlier_pixels_.end();
}

float Calibration::vdd(const uint16_t *frame) const {
  const uint8_t resolution = (frame[FRAME_CONTROL] >> 10) & 0x03;
  const float correction = pow2(this->resolution_ - resolution);
  return (correction * static_cast<int16_t>(frame[810]) - this->vdd_25_) / this->k_vdd_ + 3.3f;
}

float Calibration::ambient(const uint16_t *frame) const {
  const float vdd = this->vdd(frame);
  const float ptat = static_cast<int16_t>(frame[800]);
  const float ptat_art = ptat / (ptat * this->alpha_ptat_ + static_cast<int16_t>(frame[768])) * pow2(18);
  return (ptat_art / (1 + this->kv_ptat_ * (vdd - 3.3f)) - this->v_ptat_25_) / this->kt_ptat_ + 25;
}

void Calibration::calculate(const uint16_t *frame, float emissivity, float reflected, float *out) const {
  const uint16_t subpage = frame[FRAME_SUBPAGE] & 0x01;
  const bool chess_mode = (frame[FRAME_CONTROL] & CONTROL_CHESS_MODE) != 0;
  const bool other_mode = chess_mode != this->calibrated_in_chess_mode_;
  const float vdd = this->vdd(frame);
  const float ta = this->ambient(frame);
  const float dta = ta - 25;
  const float dvdd = vdd - 3.3f;

  float ta4 = ta + KELVIN;
  ta4 *= ta4;
  ta4 *= ta4;
  float tr4 = reflected + KELVIN;
  tr4 *= tr4;
  tr4 *= tr4;
  const float ta_tr = tr4 - (tr4 - ta4) / emissivity;

  const float kta_scale = pow2(this->kta_scale_);
  const float alpha_scale = pow2(this->alpha_scale_);
  std::array<float, 4> alpha_corr;
  alpha_corr[0] = 1 / (1 + this->ks_to_[0] * 40);
  alpha_corr[1] = 1;
  alpha_corr[2] = 1 + this->ks_to_[1] * this->ct_[2];
  alpha_corr[3] = alpha_corr[2] * (1 + this->ks_to_[2] * (this->ct_[3] - this->ct_[2]));

  const float gain = static_cast<float>(this->gain_) / static_cast<int16_t>(frame[778]);
  const float cp_drift = (1 + this->cp_kta_ * dta) * (1 + this->cp_kv_ * dvdd);
  std::array<float, 2> ir_cp;
  ir_cp[0] = static_cast<int16_t>(frame[776]) * gain - this->cp_offset_[0] * cp_drift;
  ir_cp[1] = static_cast<int16_t>(frame[808]) * gain -
             (this->cp_offset_[1] + (other_mode ? this->il_chess_[0] : 0.0f)) * cp_drift;

  for (uint16_t pixel = 0; pixel < PIXELS; pixel++) {
    const int il_pattern = (pixel / COLUMNS) % 2;
    const int pattern = chess_mode ? il_pattern ^ (pixel % 2) : il_pattern;
    if (pattern != subpage)
      continue;

    float ir = static_cast<int16_t>(frame[pixel]) * gain;
    const float kta = this->kta_[pixel] / kta_scale;
    const float kv = this->kv_[split_of(pixel)];
    ir -= this->offset_[pixel] * (1 + kta * dta) * (1 + kv * dvdd);
    if (other_mode) {
      const int conversion_pattern =
          ((pixel + 2) / 4 - (pixel + 3) / 4 + (pixel + 1) / 4 - pixel / 4) * (1 - 2 * il_pattern);
      ir += this->il_chess_[2] * (2 * il_pattern - 1) - this->il_chess_[1] * conversion_pattern;
    }
    ir -= this->tgc_ * ir_cp[subpage];
    ir /= emissivity;

    float alpha = SCALE_ALPHA * alpha_scale / this->alpha_[pixel];
    alpha *= 1 + this->ks_ta_ * dta;
    const float sx = fourth_root(alpha * alpha * alpha * (ir + alpha * ta_tr)) * this->ks_to_[1];
    const float first = fourth_root(ir / (alpha * (1 - this->ks_to_[1] * KELVIN) + sx) + ta_tr) - KELVIN;

    uint8_t range = 3;
    if (first < this->ct_[1]) {
      range = 0;
    } else if (first < this->ct_[2]) {
      range = 1;
    } else if (first < this->ct_[3]) {
      range = 2;
    }
    out[pixel] =
        fourth_root(ir / (alpha * alpha_corr[range] * (1 + this->ks_to_[range] * (first - this->ct_[range]))) + ta_tr) -
        KELVIN;
  }
}

static float median_of_four(std::array<float, 4> values) {
  std::sort(values.begin(), values.end());
  return (values[1] + values[2]) / 2;
}

void Calibration::correct_bad_pixels(float *temperatures, bool chess_mode) const {
  for (const auto &list : {this->broken_pixels_, this->outlier_pixels_}) {
    for (uint16_t pixel : list) {
      if (pixel == NO_PIXEL)
        break;
      const uint8_t row = pixel / COLUMNS;
      const uint8_t column = pixel % COLUMNS;
      if (chess_mode) {
        // The four diagonal neighbours were measured in the same subpage.
        if (row == 0) {
          if (column == 0) {
            temperatures[pixel] = temperatures[33];
          } else if (column == COLUMNS - 1) {
            temperatures[pixel] = temperatures[62];
          } else {
            temperatures[pixel] = (temperatures[pixel + 31] + temperatures[pixel + 33]) / 2;
          }
        } else if (row == ROWS - 1) {
          if (column == 0) {
            temperatures[pixel] = temperatures[705];
          } else if (column == COLUMNS - 1) {
            temperatures[pixel] = temperatures[734];
          } else {
            temperatures[pixel] = (temperatures[pixel - 33] + temperatures[pixel - 31]) / 2;
          }
        } else if (column == 0) {
          temperatures[pixel] = (temperatures[pixel - 31] + temperatures[pixel + 33]) / 2;
        } else if (column == COLUMNS - 1) {
          temperatures[pixel] = (temperatures[pixel - 33] + temperatures[pixel + 31]) / 2;
        } else {
          temperatures[pixel] = median_of_four(
              {temperatures[pixel - 33], temperatures[pixel - 31], temperatures[pixel + 31], temperatures[pixel + 33]});
        }
      } else if (column == 0) {
        temperatures[pixel] = temperatures[pixel + 1];
      } else if (column == COLUMNS - 1) {
        temperatures[pixel] = temperatures[pixel - 1];
      } else if (column != 1 && column != COLUMNS - 2 && !this->is_bad_(pixel - 2) && !this->is_bad_(pixel + 2)) {
        // Continue the slope of the flatter side.
        const float right = temperatures[pixel + 1] - temperatures[pixel + 2];
        const float left = temperatures[pixel - 1] - temperatures[pixel - 2];
        temperatures[pixel] =
            std::fabs(right) > std::fabs(left) ? temperatures[pixel - 1] + left : temperatures[pixel + 1] + right;
      } else {
        temperatures[pixel] = (temperatures[pixel - 1] + temperatures[pixel + 1]) / 2;
      }
    }
  }
}

}  // namespace esphome::mlx90640
