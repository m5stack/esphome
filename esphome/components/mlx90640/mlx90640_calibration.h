#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace esphome::mlx90640 {

static constexpr uint8_t COLUMNS = 32;
static constexpr uint8_t ROWS = 24;
static constexpr uint16_t PIXELS = COLUMNS * ROWS;
static constexpr uint16_t EEPROM_WORDS = 832;
/// RAM words of one subpage: the pixels followed by the auxiliary data.
static constexpr uint16_t RAM_WORDS = 832;
/// A subpage as read from RAM, then control register 1, then the subpage number.
static constexpr uint16_t FRAME_WORDS = RAM_WORDS + 2;
static constexpr uint16_t FRAME_CONTROL = RAM_WORDS;
static constexpr uint16_t FRAME_SUBPAGE = RAM_WORDS + 1;
static constexpr uint16_t CONTROL_CHESS_MODE = 1 << 12;
static constexpr uint8_t MAX_BAD_PIXELS = 5;
static constexpr uint16_t NO_PIXEL = 0xFFFF;

enum class CalibrationResult : uint8_t {
  CALIBRATION_RESULT_OK = 0,
  CALIBRATION_RESULT_TOO_MANY_BAD_PIXELS,
  CALIBRATION_RESULT_ADJACENT_BAD_PIXELS,
};

/// Whether a subpage read from RAM holds no 0x7FFF, which marks a word the sensor had not written yet, in the
/// auxiliary words and line starts the reference driver checks.
bool subpage_complete(const uint16_t *frame);

/// Factory calibration of one MLX90640, extracted from its EEPROM.
///
/// Follows the Melexis reference driver (mlx90640-library, Apache-2.0). Per-pixel alpha and kta are kept as scaled
/// integers like the reference does, which keeps the table at under 4 kB.
class Calibration {
 public:
  /// Extracts the parameters from the 832 EEPROM words. The parameters are usable whatever the result; the result
  /// only reports bad pixels that cannot be corrected.
  CalibrationResult load(const uint16_t *eeprom);

  /// Supply voltage measured during a subpage.
  float vdd(const uint16_t *frame) const;
  /// Temperature of the sensor itself during a subpage, in °C.
  float ambient(const uint16_t *frame) const;
  /// Writes the object temperature of every pixel the subpage measured into @p out (768 values); the other half of
  /// @p out is left alone.
  void calculate(const uint16_t *frame, float emissivity, float reflected, float *out) const;
  /// Replaces the pixels the EEPROM marks as broken or outliers with values from their neighbours.
  void correct_bad_pixels(float *temperatures, bool chess_mode) const;
  /// Whether the device was calibrated in chess mode, which is the mode it reads best in.
  bool calibrated_in_chess_mode() const { return this->calibrated_in_chess_mode_; }
  uint8_t bad_pixel_count() const;

 protected:
  void load_alpha_(const uint16_t *eeprom);
  void load_offset_(const uint16_t *eeprom);
  void load_kta_(const uint16_t *eeprom);
  CalibrationResult load_bad_pixels_(const uint16_t *eeprom);
  bool is_bad_(uint16_t pixel) const;

  int16_t k_vdd_{0};
  int16_t vdd_25_{0};
  float kv_ptat_{0};
  float kt_ptat_{0};
  uint16_t v_ptat_25_{0};
  float alpha_ptat_{0};
  int16_t gain_{0};
  float tgc_{0};
  float cp_kv_{0};
  float cp_kta_{0};
  uint8_t resolution_{0};
  bool calibrated_in_chess_mode_{false};
  float ks_ta_{0};
  std::array<float, 4> ks_to_{};
  std::array<int16_t, 4> ct_{};
  std::array<float, 2> cp_alpha_{};
  std::array<int16_t, 2> cp_offset_{};
  std::array<float, 3> il_chess_{};
  /// kv only differs between the four combinations of odd and even row and column.
  std::array<float, 4> kv_{};
  uint8_t alpha_scale_{0};
  uint8_t kta_scale_{0};
  std::array<uint16_t, PIXELS> alpha_{};
  std::array<int16_t, PIXELS> offset_{};
  std::array<int8_t, PIXELS> kta_{};
  std::array<uint16_t, MAX_BAD_PIXELS> broken_pixels_{};
  std::array<uint16_t, MAX_BAD_PIXELS> outlier_pixels_{};
};

}  // namespace esphome::mlx90640
