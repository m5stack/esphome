#include <gtest/gtest.h>

#include "esphome/components/m5_unit_rollercan/m5_unit_rollercan.h"
#include "roller_bus.h"

namespace esphome::m5_unit_rollercan::testing {

class M5UnitRollerCANTest : public ::testing::Test {
 protected:
  void SetUp() override {
    this->bus_.regs[REG_FIRMWARE_VERSION] = 3;
    this->hub_.set_i2c_bus(&this->bus_);
    this->hub_.set_i2c_address(0x64);
  }

  RollerBus bus_;
  M5UnitRollerCAN hub_;
};

TEST_F(M5UnitRollerCANTest, MissingUnitWarnsWithoutFailing) {
  this->bus_.absent = true;
  this->hub_.setup();
  EXPECT_FALSE(this->hub_.is_failed());
  EXPECT_TRUE(this->hub_.status_has_warning());
  EXPECT_FALSE(this->hub_.write_motor(true));
}

TEST_F(M5UnitRollerCANTest, UpdateConnectsOnceTheUnitAnswers) {
  this->bus_.absent = true;
  this->hub_.setup();
  this->bus_.absent = false;
  this->hub_.update();
  EXPECT_FALSE(this->hub_.status_has_warning());
  EXPECT_TRUE(this->hub_.write_motor(true));
  EXPECT_EQ(this->bus_.regs[REG_OUTPUT], 1);
}

TEST_F(M5UnitRollerCANTest, LostUnitWarnsAndReconnects) {
  this->hub_.setup();
  this->bus_.absent = true;
  this->hub_.update();
  EXPECT_TRUE(this->hub_.status_has_warning());
  this->bus_.absent = false;
  this->hub_.update();
  EXPECT_FALSE(this->hub_.status_has_warning());
}

// The unit holds targets in hundredths, little endian
TEST_F(M5UnitRollerCANTest, TargetsAreWrittenInHundredths) {
  this->hub_.setup();
  EXPECT_TRUE(this->hub_.write_target(REG_SPEED, 2400.0f));
  EXPECT_EQ(this->bus_.get_i32(REG_SPEED), 240000);
  EXPECT_TRUE(this->hub_.write_target(REG_POSITION, -90.25f));
  EXPECT_EQ(this->bus_.get_i32(REG_POSITION), -9025);
}

TEST_F(M5UnitRollerCANTest, ModeIsWritten) {
  this->hub_.setup();
  EXPECT_TRUE(this->hub_.write_mode(Mode::MODE_POSITION));
  EXPECT_EQ(this->bus_.regs[REG_MODE], 2);
}

TEST_F(M5UnitRollerCANTest, ResetStallWritesOne) {
  this->hub_.setup();
  EXPECT_TRUE(this->hub_.reset_stall());
  EXPECT_EQ(this->bus_.regs[REG_STALL_RESET], 1);
}

// A colour set while the unit is away is written, in B, G, R order and in user mode, once it answers
TEST_F(M5UnitRollerCANTest, LedSetMeanwhileIsWrittenOnConnect) {
  this->bus_.absent = true;
  this->hub_.setup();
  EXPECT_FALSE(this->hub_.write_led(255, 128, 0));
  this->bus_.absent = false;
  this->hub_.update();
  EXPECT_EQ(this->bus_.regs[REG_RGB], 0);
  EXPECT_EQ(this->bus_.regs[REG_RGB + 1], 128);
  EXPECT_EQ(this->bus_.regs[REG_RGB + 2], 255);
  EXPECT_EQ(this->bus_.regs[REG_RGB_MODE], 1);
  EXPECT_EQ(this->bus_.regs[REG_RGB_BRIGHTNESS], 100);
}

// The menu on the unit can change the LED mode and brightness; the next colour sets them back
TEST_F(M5UnitRollerCANTest, LaterColoursSetTheModeAndBrightnessAgain) {
  this->hub_.setup();
  this->hub_.write_led(1, 2, 3);
  this->bus_.regs[REG_RGB_MODE] = 0;
  this->bus_.regs[REG_RGB_BRIGHTNESS] = 50;
  this->hub_.write_led(4, 5, 6);
  EXPECT_EQ(this->bus_.regs[REG_RGB], 6);
  EXPECT_EQ(this->bus_.regs[REG_RGB + 2], 4);
  EXPECT_EQ(this->bus_.regs[REG_RGB_MODE], 1);
  EXPECT_EQ(this->bus_.regs[REG_RGB_BRIGHTNESS], 100);
}

// Without a light the LED keeps the unit's own status colours
TEST_F(M5UnitRollerCANTest, LedIsLeftAloneWithoutALight) {
  this->hub_.setup();
  this->hub_.update();
  EXPECT_EQ(this->bus_.regs[REG_RGB_MODE], 0);
}

// A target write must neither select a mode nor overwrite another mode's target.
TEST_F(M5UnitRollerCANTest, SpeedAndCurrentTargetsRemainIndependent) {
  this->hub_.setup();
  EXPECT_TRUE(this->hub_.write_mode(Mode::MODE_SPEED));
  EXPECT_TRUE(this->hub_.write_target(REG_SPEED, 1.0f));
  EXPECT_TRUE(this->hub_.write_target(REG_CURRENT, 1200.0f));
  EXPECT_EQ(this->bus_.get_i32(REG_SPEED), 100);
  EXPECT_EQ(this->bus_.get_i32(REG_CURRENT), 120000);
  EXPECT_EQ(this->bus_.regs[REG_MODE], 1);
  EXPECT_TRUE(this->hub_.write_target(REG_SPEED_MAX_CURRENT, 300.0f));
  EXPECT_TRUE(this->hub_.write_target(REG_POSITION_MAX_CURRENT, 200.0f));
  EXPECT_EQ(this->bus_.get_i32(REG_SPEED_MAX_CURRENT), 30000);
  EXPECT_EQ(this->bus_.get_i32(REG_POSITION_MAX_CURRENT), 20000);
  EXPECT_EQ(this->bus_.get_i32(REG_CURRENT), 120000);
}

TEST_F(M5UnitRollerCANTest, AllFourModesMatchTheRollerCANProtocol) {
  this->hub_.setup();
  for (auto mode : {Mode::MODE_SPEED, Mode::MODE_POSITION, Mode::MODE_CURRENT, Mode::MODE_ENCODER}) {
    EXPECT_TRUE(this->hub_.write_mode(mode));
    EXPECT_EQ(this->bus_.regs[0x01], static_cast<uint8_t>(mode));
    EXPECT_EQ(this->bus_.regs[REG_OUTPUT], 0);
  }
}

}  // namespace esphome::m5_unit_rollercan::testing
