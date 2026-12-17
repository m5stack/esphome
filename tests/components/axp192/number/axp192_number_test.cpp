// Tests for the AXP192 number entities. Living in this subdirectory also tells
// the unit test harness to compile the `number` platform of this component.

#include <gtest/gtest.h>

#include "esphome/components/axp192/number/axp192_number.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

TEST_F(Axp192Test, NumberPublishesTheValueTheChipHolds) {
  this->bus_.poke(0x31, 0x05);  // VOFF code 5 = 3.1 V

  AXP192Number entity;
  entity.set_parent(&this->axp_);
  entity.set_number_name("voff_voltage");
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  ASSERT_TRUE(entity.has_state());
  EXPECT_FLOAT_EQ(entity.state, 3100.0f);
}

TEST_F(Axp192Test, NumberWritesTheNearestCode) {
  AXP192Number entity;
  entity.set_parent(&this->axp_);
  entity.set_number_name("voff_voltage");
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  entity.make_call().set_value(3040.0f).perform();

  EXPECT_EQ(this->bus_.read(0x31) & 0x07, 0x04);  // 3.0 V
  EXPECT_FLOAT_EQ(entity.state, 3000.0f) << "the state must show what the chip holds";
}

TEST_F(Axp192Test, NumberClampsToTheCodesTheSettingHas) {
  AXP192Number entity;
  entity.set_parent(&this->axp_);
  entity.set_number_name("voff_voltage");
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  entity.make_call().set_value(9000.0f).perform();
  EXPECT_EQ(this->bus_.read(0x31) & 0x07, 0x07);
  EXPECT_FLOAT_EQ(entity.state, 3300.0f);

  entity.make_call().set_value(0.0f).perform();
  EXPECT_EQ(this->bus_.read(0x31) & 0x07, 0x00);
  EXPECT_FLOAT_EQ(entity.state, 2600.0f);
}

TEST_F(Axp192Test, NumberKeepsTheBitsThatShareItsRegister) {
  // REG 8AH bit 7 is the timer's timeout flag; the count is bits 6:0.
  this->bus_.poke(0x8A, 0x80);

  AXP192Number entity;
  entity.set_parent(&this->axp_);
  entity.set_number_name("timer_minutes");
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  entity.make_call().set_value(45.0f).perform();

  EXPECT_EQ(this->bus_.read(0x8A), 0xAD);
  EXPECT_FLOAT_EQ(entity.state, 45.0f);
}

TEST_F(Axp192Test, NumberFailsOnAnUnknownSetting) {
  AXP192Number entity;
  entity.set_parent(&this->axp_);
  entity.set_number_name("battery_low_warning");  // an AXP2101 setting
  entity.setup();

  EXPECT_TRUE(entity.is_failed());
}

}  // namespace esphome::axp192::testing
