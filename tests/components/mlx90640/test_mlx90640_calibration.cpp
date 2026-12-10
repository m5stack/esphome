#include <gtest/gtest.h>

#include <algorithm>
#include <array>
#include <cmath>

#include "esphome/components/mlx90640/mlx90640.h"
#include "esphome/components/mlx90640/mlx90640_calibration.h"
#include "mlx90640_fixture.h"

namespace esphome::mlx90640::testing {

template<size_t N> static std::array<uint16_t, N> copy_of(const uint16_t (&words)[N]) {
  std::array<uint16_t, N> out;
  std::copy(std::begin(words), std::end(words), out.begin());
  return out;
}

/// The fixture's EEPROM with its outlier flags cleared, so a test controls every bad pixel.
static std::array<uint16_t, EEPROM_WORDS> without_bad_pixels() {
  auto eeprom = copy_of(EE);
  for (uint16_t pixel = 0; pixel < PIXELS; pixel++)
    eeprom[64 + pixel] &= ~0x0001;
  return eeprom;
}

TEST(MLX90640CalibrationTest, MatchesTheReferenceDriver) {
  Calibration calibration;
  EXPECT_EQ(calibration.load(EE), CalibrationResult::CALIBRATION_RESULT_OK);
  std::array<float, PIXELS> to;
  to.fill(NAN);
  calibration.calculate(F0, 0.95f, calibration.ambient(F0) - 8, to.data());
  calibration.calculate(F1, 0.95f, calibration.ambient(F1) - 8, to.data());
  calibration.correct_bad_pixels(to.data(), true);
  for (uint16_t pixel = 0; pixel < PIXELS; pixel++)
    EXPECT_NEAR(to[pixel], EXPECTED[pixel], 0.01f) << "pixel " << pixel;
}

TEST(MLX90640CalibrationTest, AmbientMatchesTheReferenceDriver) {
  Calibration calibration;
  calibration.load(EE);
  EXPECT_NEAR(calibration.ambient(F0), EXPECTED_AMBIENT[0], 0.001f);
  EXPECT_NEAR(calibration.ambient(F1), EXPECTED_AMBIENT[1], 0.001f);
}

TEST(MLX90640CalibrationTest, EachSubpageWritesHalfThePixelsInAChessPattern) {
  Calibration calibration;
  calibration.load(EE);
  std::array<float, PIXELS> to;
  to.fill(NAN);
  calibration.calculate(F0, 0.95f, 30, to.data());
  for (uint16_t pixel = 0; pixel < PIXELS; pixel++) {
    const bool subpage_0 = ((pixel / COLUMNS) % 2) == (pixel % 2);
    EXPECT_EQ(std::isnan(to[pixel]), !subpage_0) << "pixel " << pixel;
  }
}

TEST(MLX90640CalibrationTest, ReadsTheUnitsCalibrationMode) {
  Calibration calibration;
  calibration.load(EE);
  EXPECT_TRUE(calibration.calibrated_in_chess_mode());
  // This unit has four outlier pixels.
  EXPECT_EQ(calibration.bad_pixel_count(), 4);
}

TEST(MLX90640CalibrationTest, ReportsBadPixelsItCannotCorrect) {
  // A broken pixel reads as zero. With its four outliers this unit can take no more.
  auto eeprom = copy_of(EE);
  eeprom[64 + 300] = 0;
  Calibration calibration;
  EXPECT_EQ(calibration.load(eeprom.data()), CalibrationResult::CALIBRATION_RESULT_TOO_MANY_BAD_PIXELS);

  eeprom = without_bad_pixels();
  for (uint16_t pixel : {100, 300, 500, 700})
    eeprom[64 + pixel] = 0;
  EXPECT_EQ(calibration.load(eeprom.data()), CalibrationResult::CALIBRATION_RESULT_OK);
  EXPECT_EQ(calibration.bad_pixel_count(), 4);

  eeprom = without_bad_pixels();
  eeprom[64 + 200] = 0;
  eeprom[64 + 200 + COLUMNS + 1] = 0;
  EXPECT_EQ(calibration.load(eeprom.data()), CalibrationResult::CALIBRATION_RESULT_ADJACENT_BAD_PIXELS);
}

TEST(MLX90640CalibrationTest, BrokenPixelTakesItsNeighboursValue) {
  auto eeprom = without_bad_pixels();
  const uint16_t broken = 5 * COLUMNS + 7;
  eeprom[64 + broken] = 0;
  Calibration calibration;
  ASSERT_EQ(calibration.load(eeprom.data()), CalibrationResult::CALIBRATION_RESULT_OK);
  std::array<float, PIXELS> to;
  for (uint16_t pixel = 0; pixel < PIXELS; pixel++)
    to[pixel] = pixel;
  calibration.correct_bad_pixels(to.data(), true);
  // In chess mode the median of the four diagonal neighbours, which were measured in the same subpage.
  EXPECT_FLOAT_EQ(to[broken], broken);
  calibration.correct_bad_pixels(to.data(), false);
  EXPECT_FLOAT_EQ(to[broken], broken);
}

TEST(MLX90640CalibrationTest, SubpageWithUnwrittenWordsIsIncomplete) {
  EXPECT_TRUE(subpage_complete(F0));
  auto frame = copy_of(F0);
  frame[PIXELS] = 0x7FFF;
  EXPECT_FALSE(subpage_complete(frame.data()));

  // Auxiliary words the reference driver does not check may hold anything.
  frame = copy_of(F0);
  frame[PIXELS + 1] = 0x7FFF;
  EXPECT_TRUE(subpage_complete(frame.data()));

  // Only line starts of the subpage's own parity are checked.
  frame = copy_of(F0);
  frame[1 * COLUMNS] = 0x7FFF;
  EXPECT_TRUE(subpage_complete(frame.data()));
  frame[2 * COLUMNS] = 0x7FFF;
  EXPECT_FALSE(subpage_complete(frame.data()));
}

TEST(MLX90640CalibrationTest, PaletteRunsFromBlackToWhite) {
  EXPECT_EQ(thermal_color(0.0f), 0x000000u);
  EXPECT_EQ(thermal_color(1.0f), 0xFFFFFFu);
  EXPECT_EQ(thermal_color(-3.0f), 0x000000u);
  EXPECT_EQ(thermal_color(7.0f), 0xFFFFFFu);
  EXPECT_EQ(thermal_color(NAN), 0x000000u);
  EXPECT_EQ(thermal_color(0.6f), 0xFF6C00u);
}

}  // namespace esphome::mlx90640::testing
