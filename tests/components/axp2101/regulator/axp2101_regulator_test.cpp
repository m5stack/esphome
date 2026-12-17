// Tests for the AXP2101 regulator provider. The fake bus in the shared
// fixture records register writes, so these tests check both the policy from
// the regulator base class and the rail registers underneath it.

#include <gtest/gtest.h>

#include "esphome/components/axp2101/regulator/axp2101_regulator.h"

#include "../axp2101_test.h"

namespace esphome::axp2101::testing {

namespace {

constexpr uint8_t ALDO_ENABLE_REG = 0x90;
constexpr uint8_t ALDO1_VSEL_REG = 0x92;

void configure(AXP2101Regulator &regulator, axp_base::AxpComponent *parent, const char *rail) {
  regulator.set_parent(parent);
  regulator.set_rail_name(rail);
  regulator.set_regulator_name(rail);
}

}  // namespace

TEST_F(Axp2101Test, RegulatorAppliesTheVoltageBeforeEnabling) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "ALDO1");
  regulator.set_startup_voltage(3000);
  regulator.set_boot_on(true);

  regulator.setup();

  ASSERT_FALSE(regulator.is_failed());
  EXPECT_EQ(this->bus_.read(ALDO1_VSEL_REG) & 0x1F, 25);  // 3000 mV
  EXPECT_EQ(this->bus_.read(ALDO_ENABLE_REG) & 0x01, 0x01);
  EXPECT_TRUE(regulator.is_enabled());

  uint16_t millivolt = 0;
  EXPECT_TRUE(regulator.get_voltage(millivolt));
  EXPECT_EQ(millivolt, 3000);
}

TEST_F(Axp2101Test, RegulatorWithoutBootOnOnlySetsTheVoltage) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "ALDO1");
  regulator.set_startup_voltage(3000);

  regulator.setup();

  ASSERT_FALSE(regulator.is_failed());
  EXPECT_EQ(this->bus_.read(ALDO1_VSEL_REG) & 0x1F, 25);
  EXPECT_EQ(this->bus_.read(ALDO_ENABLE_REG) & 0x01, 0);
  EXPECT_FALSE(regulator.is_enabled());
}

TEST_F(Axp2101Test, RegulatorWithoutOptionsDoesNotTouchTheBus) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "ALDO1");

  regulator.setup();

  ASSERT_FALSE(regulator.is_failed());
  EXPECT_EQ(this->bus_.writes, 0u);
  EXPECT_FALSE(regulator.is_enabled());
}

TEST_F(Axp2101Test, AlwaysOnRegulatorEnablesAtBootAndCannotBeDisabled) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "ALDO1");
  regulator.set_always_on(true);

  regulator.setup();
  ASSERT_TRUE(regulator.is_enabled());

  EXPECT_FALSE(regulator.disable());
  EXPECT_TRUE(regulator.is_enabled());
  EXPECT_EQ(this->bus_.read(ALDO_ENABLE_REG) & 0x01, 0x01);
}

TEST_F(Axp2101Test, BootOnRegulatorCanBeDisabledLater) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "ALDO1");
  regulator.set_boot_on(true);

  regulator.setup();
  ASSERT_TRUE(regulator.is_enabled());

  EXPECT_TRUE(regulator.disable());
  EXPECT_FALSE(regulator.is_enabled());
  EXPECT_EQ(this->bus_.read(ALDO_ENABLE_REG) & 0x01, 0);
}

TEST_F(Axp2101Test, StartupVoltageOutsideTheRailWindowFailsSetup) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "ALDO1");
  regulator.set_startup_voltage(4500);

  regulator.setup();

  // ALDO1 stops at 3.5 V. Nothing may be written for a voltage it cannot make.
  EXPECT_TRUE(regulator.is_failed());
  EXPECT_EQ(this->bus_.writes, 0u);
}

TEST_F(Axp2101Test, RegulatorRejectsAVoltageTheRailCannotProduce) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "ALDO1");
  regulator.setup();
  ASSERT_FALSE(regulator.is_failed());

  EXPECT_TRUE(regulator.set_voltage(3000));
  // ALDO1 moves in 100 mV steps, so 3.05 V is not reachable.
  EXPECT_FALSE(regulator.set_voltage(3050));
  EXPECT_EQ(this->bus_.read(ALDO1_VSEL_REG) & 0x1F, 25);
}

TEST_F(Axp2101Test, ConfiguredVoltageLimitsNarrowTheRailWindow) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "ALDO1");
  regulator.set_min_voltage(2000);
  regulator.set_max_voltage(3000);
  regulator.setup();
  ASSERT_FALSE(regulator.is_failed());

  uint16_t min_mv = 0;
  uint16_t max_mv = 0;
  ASSERT_TRUE(regulator.get_voltage_limits(min_mv, max_mv));
  EXPECT_EQ(min_mv, 2000);
  EXPECT_EQ(max_mv, 3000);
  EXPECT_FALSE(regulator.set_voltage(1800));
  EXPECT_FALSE(regulator.set_voltage(3300));
  EXPECT_TRUE(regulator.set_voltage(2500));
}

TEST_F(Axp2101Test, ConfiguredRangeOutsideTheRailWindowFailsSetup) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "ALDO1");
  regulator.set_min_voltage(4000);
  regulator.set_max_voltage(5000);

  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
}

TEST_F(Axp2101Test, MultiWindowRailReportsItsWholeWindow) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "DCDC3");
  regulator.setup();
  ASSERT_FALSE(regulator.is_failed());

  uint16_t min_mv = 0;
  uint16_t max_mv = 0;
  ASSERT_TRUE(regulator.get_voltage_limits(min_mv, max_mv));
  EXPECT_EQ(min_mv, 500);
  EXPECT_EQ(max_mv, 3400);
}

TEST_F(Axp2101Test, UnknownRailFailsSetup) {
  AXP2101Regulator regulator;
  configure(regulator, &this->axp_, "DCDC9");

  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
}

TEST_F(Axp2101Test, MissingRailNameFailsSetup) {
  AXP2101Regulator regulator;
  regulator.set_parent(&this->axp_);

  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
}

TEST_F(Axp2101Test, MissingParentFailsSetup) {
  AXP2101Regulator regulator;
  regulator.set_rail_name("ALDO1");

  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
}

}  // namespace esphome::axp2101::testing
