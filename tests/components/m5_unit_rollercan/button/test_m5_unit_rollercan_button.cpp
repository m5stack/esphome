#include <gtest/gtest.h>

#include "esphome/components/m5_unit_rollercan/button/m5_unit_rollercan_button.h"
#include "../roller_bus.h"

namespace esphome::m5_unit_rollercan::testing {

class TestRestorePIDButton final : public M5UnitRollerCANRestorePIDButton {
 public:
  using M5UnitRollerCANRestorePIDButton::press_action;
};

class M5UnitRollerCANButtonTest : public ::testing::Test {
 protected:
  void SetUp() override {
    this->hub_.set_i2c_bus(&this->bus_);
    this->hub_.set_i2c_address(0x64);
    this->hub_.setup();
    this->button_.set_parent(&this->hub_);
  }

  RollerBus bus_;
  M5UnitRollerCAN hub_;
  TestRestorePIDButton button_;
};

TEST_F(M5UnitRollerCANButtonTest, RestoreWritesBothLoopsWithoutStartingMotor) {
  this->button_.press_action();
  ASSERT_EQ(this->bus_.writes.size(), 2);
  EXPECT_EQ(this->bus_.writes[0].reg, REG_SPEED_PID);
  EXPECT_EQ(this->bus_.writes[0].size, 12);
  EXPECT_EQ(this->bus_.writes[1].reg, REG_POSITION_PID);
  EXPECT_EQ(this->bus_.writes[1].size, 12);
  EXPECT_EQ(this->bus_.get_i32(REG_SPEED_PID), 1500000);
  EXPECT_EQ(this->bus_.get_i32(REG_SPEED_PID + 4), 100000);
  EXPECT_EQ(this->bus_.get_i32(REG_SPEED_PID + 8), 40000000);
  EXPECT_EQ(this->bus_.get_i32(REG_POSITION_PID), 1500000);
  EXPECT_EQ(this->bus_.get_i32(REG_POSITION_PID + 4), 30);
  EXPECT_EQ(this->bus_.get_i32(REG_POSITION_PID + 8), 40000000);
  EXPECT_EQ(this->bus_.regs[REG_OUTPUT], 0);
}

TEST_F(M5UnitRollerCANButtonTest, RestoreRejectsEnabledOutput) {
  this->bus_.regs[REG_OUTPUT] = 1;
  this->button_.press_action();
  EXPECT_TRUE(this->bus_.writes.empty());
  EXPECT_EQ(this->bus_.regs[REG_OUTPUT], 1);
}

}  // namespace esphome::m5_unit_rollercan::testing
