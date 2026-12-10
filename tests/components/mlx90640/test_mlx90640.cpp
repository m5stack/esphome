#include <gtest/gtest.h>

#include <algorithm>
#include <array>
#include <numeric>

#include "esphome/components/mlx90640/mlx90640.h"
#include "esphome/core/application.h"
#include "mlx90640_bus.h"
#include "mlx90640_fixture.h"

namespace esphome::mlx90640::testing {

class MLX90640Test : public ::testing::Test {
 protected:
  void SetUp() override {
    std::copy(std::begin(EE), std::end(EE), this->bus_.eeprom.begin());
    this->hub_.set_i2c_bus(&this->bus_);
    this->hub_.set_i2c_address(0x33);
  }

  /// Runs loop passes a status poll apart.
  void run_loops_(int passes) {
    for (int i = 0; i < passes; i++) {
      this->now_ += 200;
      LoopBlockingGuard guard{nullptr, nullptr, this->now_};
      this->hub_.loop();
    }
  }

  MLX90640Bus bus_;
  MLX90640Component hub_;
  uint32_t now_{1000};
};

TEST_F(MLX90640Test, SetupSetsTheRefreshRateAndChessMode) {
  this->hub_.set_refresh_rate(RefreshRate::REFRESH_RATE_4HZ);
  this->hub_.setup();
  EXPECT_FALSE(this->hub_.is_failed());
  // Resolution and the low bits stay; the rate moves to 4 Hz and chess mode is set.
  EXPECT_EQ(this->bus_.control, 0x1981);
}

TEST_F(MLX90640Test, MissingSensorFailsSetup) {
  this->bus_.absent = true;
  this->hub_.setup();
  EXPECT_TRUE(this->hub_.is_failed());
}

TEST_F(MLX90640Test, BothSubpagesMakeOneImage) {
  this->hub_.setup();
  this->bus_.finish_subpage(F0);
  this->run_loops_(3);
  EXPECT_EQ(this->hub_.get_image_count(), 0u);
  EXPECT_EQ(this->bus_.status & 0x0008, 0) << "the new data flag is cleared";

  this->bus_.finish_subpage(F1);
  this->run_loops_(3);
  ASSERT_EQ(this->hub_.get_image_count(), 1u);
  for (uint16_t pixel = 0; pixel < PIXELS; pixel++)
    EXPECT_NEAR(this->hub_.get_temperatures()[pixel], EXPECTED[pixel], 0.01f) << "pixel " << pixel;
  EXPECT_NEAR(this->hub_.get_min_temperature(), *std::min_element(std::begin(EXPECTED), std::end(EXPECTED)), 0.01f);
  EXPECT_NEAR(this->hub_.get_max_temperature(), *std::max_element(std::begin(EXPECTED), std::end(EXPECTED)), 0.01f);
  EXPECT_NEAR(this->hub_.get_average_temperature(),
              std::accumulate(std::begin(EXPECTED), std::end(EXPECTED), 0.0f) / PIXELS, 0.01f);
  EXPECT_NEAR(this->hub_.get_ambient_temperature(), EXPECTED_AMBIENT[1], 0.001f);
  EXPECT_FLOAT_EQ(this->hub_.get_temperature(31, 23), this->hub_.get_temperatures()[PIXELS - 1]);
}

TEST_F(MLX90640Test, SubpageOverwrittenWhileReadingIsDropped) {
  this->hub_.setup();
  // Subpage 0 is replaced by subpage 1 halfway through reading it.
  this->bus_.overwrite_after_ram_reads = 10;
  this->bus_.overwrite_with = F1;
  this->bus_.finish_subpage(F0);
  this->run_loops_(4);
  // Subpage 1 was read whole, subpage 0 was not, so there is no image yet.
  EXPECT_EQ(this->hub_.get_image_count(), 0u);
  this->bus_.finish_subpage(F0);
  this->run_loops_(3);
  EXPECT_EQ(this->hub_.get_image_count(), 1u);
}

TEST_F(MLX90640Test, IncompleteSubpageIsDropped) {
  this->hub_.setup();
  std::array<uint16_t, FRAME_WORDS> unfinished;
  std::copy(std::begin(F0), std::end(F0), unfinished.begin());
  unfinished[PIXELS] = 0x7FFF;
  this->bus_.finish_subpage(unfinished.data());
  this->run_loops_(3);
  this->bus_.finish_subpage(F1);
  this->run_loops_(3);
  EXPECT_EQ(this->hub_.get_image_count(), 0u);
}

TEST_F(MLX90640Test, LostSensorWarnsUntilTheNextImage) {
  this->hub_.setup();
  this->bus_.absent = true;
  this->run_loops_(2);
  EXPECT_TRUE(this->hub_.status_has_warning());
  EXPECT_FALSE(this->hub_.is_failed());

  this->bus_.absent = false;
  this->bus_.finish_subpage(F0);
  this->run_loops_(3);
  this->bus_.finish_subpage(F1);
  this->run_loops_(3);
  EXPECT_EQ(this->hub_.get_image_count(), 1u);
  EXPECT_FALSE(this->hub_.status_has_warning());
}

TEST_F(MLX90640Test, StatusIsPolledAtAQuarterOfTheSubpage) {
  this->hub_.setup();
  this->run_loops_(1);
  this->bus_.finish_subpage(F0);
  // At 2 Hz a subpage takes 500 ms, so the status is read every 125 ms.
  this->now_ += 100;
  {
    LoopBlockingGuard guard{nullptr, nullptr, this->now_};
    this->hub_.loop();
  }
  EXPECT_NE(this->bus_.status & 0x0008, 0) << "polled too early";
  this->now_ += 25;
  {
    LoopBlockingGuard guard{nullptr, nullptr, this->now_};
    this->hub_.loop();
  }
  EXPECT_EQ(this->bus_.status & 0x0008, 0);
}

}  // namespace esphome::mlx90640::testing
