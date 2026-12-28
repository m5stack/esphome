#include <gtest/gtest.h>

#include "esphome/components/m5_unit_rollercan/number/m5_unit_rollercan_number.h"
#include "../roller_bus.h"

namespace esphome::m5_unit_rollercan::testing {

class M5UnitRollerCANNumberTest : public ::testing::Test {
 protected:
  void SetUp() override {
    this->hub_.set_i2c_bus(&this->bus_);
    this->hub_.set_i2c_address(0x64);
    this->speed_.traits.set_min_value(-21000);
    this->speed_.traits.set_max_value(21000);
    this->speed_.traits.set_step(1);
    this->speed_.set_parent(&this->hub_);
    this->hub_.add_target_number(REG_SPEED, &this->speed_);
  }

  RollerBus bus_;
  M5UnitRollerCAN hub_;
  M5UnitRollerCANNumber speed_{REG_SPEED};
};

TEST_F(M5UnitRollerCANNumberTest, NumberShowsTheUnitsTarget) {
  this->bus_.set_i32(REG_SPEED, -150000);
  this->hub_.setup();
  EXPECT_FLOAT_EQ(this->speed_.state, -1500.0f);
}

TEST_F(M5UnitRollerCANNumberTest, NumberSetsTheTarget) {
  this->hub_.setup();
  this->speed_.make_call().set_value(1200).perform();
  EXPECT_EQ(this->bus_.get_i32(REG_SPEED), 120000);
  EXPECT_FLOAT_EQ(this->speed_.state, 1200.0f);
}

TEST_F(M5UnitRollerCANNumberTest, FailedWriteKeepsTheState) {
  this->hub_.setup();
  this->bus_.absent = true;
  this->speed_.make_call().set_value(1200).perform();
  EXPECT_FLOAT_EQ(this->speed_.state, 0.0f);
}

}  // namespace esphome::m5_unit_rollercan::testing
