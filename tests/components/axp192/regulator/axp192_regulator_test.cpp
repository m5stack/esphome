// Tests for the AXP192 regulator platform.

#include <gtest/gtest.h>

#include "esphome/components/axp192/regulator/axp192_regulator.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

namespace {

void configure(AXP192Regulator &regulator, axp_base::AxpComponent *parent, const char *rail) {
  regulator.set_parent(parent);
  regulator.set_rail_name(rail);
}

}  // namespace

TEST_F(Axp192Test, RegulatorKnowsTheWindowOfItsRail) {
  AXP192Regulator regulator;
  configure(regulator, &this->axp_, "DCDC2");
  regulator.setup();
  ASSERT_FALSE(regulator.is_failed());

  uint16_t min_mv = 0;
  uint16_t max_mv = 0;
  ASSERT_TRUE(regulator.get_voltage_limits(min_mv, max_mv));
  EXPECT_EQ(min_mv, 700);
  EXPECT_EQ(max_mv, 2275);
}

TEST_F(Axp192Test, RegulatorAppliesTheStartupVoltageBeforeSwitchingOn) {
  AXP192Regulator regulator;
  configure(regulator, &this->axp_, "LDO3");
  regulator.set_startup_voltage(3300);
  regulator.set_boot_on(true);
  regulator.setup();
  ASSERT_FALSE(regulator.is_failed());

  EXPECT_EQ(this->bus_.read(0x28) & 0x0F, 0x0F);
  EXPECT_TRUE(regulator.is_enabled());
  EXPECT_EQ(this->bus_.read(0x12) & 0x08, 0x08);
}

TEST_F(Axp192Test, RegulatorRefusesToDisableAnAlwaysOnRail) {
  AXP192Regulator regulator;
  configure(regulator, &this->axp_, "DCDC3");
  regulator.set_always_on(true);
  regulator.setup();
  ASSERT_FALSE(regulator.is_failed());

  EXPECT_FALSE(regulator.disable());
  EXPECT_TRUE(regulator.is_enabled());
}

TEST_F(Axp192Test, RegulatorRejectsAVoltageItsRailCannotProduce) {
  AXP192Regulator regulator;
  configure(regulator, &this->axp_, "DCDC2");
  regulator.setup();
  ASSERT_FALSE(regulator.is_failed());

  // DCDC2 stops at 2.275 V, so 2.3 V is out of reach.
  EXPECT_FALSE(regulator.set_voltage(2300));
  EXPECT_TRUE(regulator.set_voltage(2275));
}

TEST_F(Axp192Test, RegulatorWithoutVoltageControlOnlySwitches) {
  AXP192Regulator regulator;
  configure(regulator, &this->axp_, "EXTEN");
  regulator.setup();
  ASSERT_FALSE(regulator.is_failed());

  EXPECT_FALSE(regulator.has_voltage_control());

  uint16_t min_mv = 0;
  uint16_t max_mv = 0;
  EXPECT_FALSE(regulator.get_voltage_limits(min_mv, max_mv));

  ASSERT_TRUE(regulator.enable());
  EXPECT_EQ(this->bus_.read(0x12) & 0x40, 0x40);
}

TEST_F(Axp192Test, RegulatorFailsOnAnUnknownRail) {
  AXP192Regulator regulator;
  configure(regulator, &this->axp_, "ALDO2");
  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
}

}  // namespace esphome::axp192::testing
