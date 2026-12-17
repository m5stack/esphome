// Tests for the AXP192 select entities. Living in this subdirectory also tells
// the unit test harness to compile the `select` platform of this component.

#include <gtest/gtest.h>

#include "esphome/components/axp192/select/axp192_select.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

namespace {

// Mirror of what the select platform passes as the option table.
const char *const CHARGE_CURRENT_OPTIONS[] = {"100mA",  "190mA",  "280mA",  "360mA", "450mA", "550mA",
                                              "630mA",  "700mA",  "780mA",  "880mA", "960mA", "1000mA",
                                              "1080mA", "1160mA", "1240mA", "1320mA"};
const char *const CHARGE_VOLTAGE_OPTIONS[] = {"4.1V", "4.15V", "4.2V", "4.36V"};
const char *const BACKUP_BATTERY_OPTIONS[] = {"3.1V", "3.0V", "2.5V"};

}  // namespace

TEST_F(Axp192Test, SelectPublishesTheStateTheChipIsIn) {
  // REG 33H code 11 is 1000 mA, which is option 11 of the table above.
  this->bus_.poke(0x33, 0x0B);

  AXP192Select entity;
  entity.set_parent(&this->axp_);
  entity.set_select_name("charge_current");
  entity.traits.set_options_static(CHARGE_CURRENT_OPTIONS, 16);
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  EXPECT_EQ(entity.active_index(), 11u);
  EXPECT_EQ(entity.current_option(), "1000mA");
}

TEST_F(Axp192Test, SelectWritesTheCodeOfTheChosenOption) {
  AXP192Select entity;
  entity.set_parent(&this->axp_);
  entity.set_select_name("charge_voltage");
  entity.traits.set_options_static(CHARGE_VOLTAGE_OPTIONS, 4);
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  entity.make_call().set_index(3).perform();

  EXPECT_EQ(this->bus_.read(0x33) & 0x60, 0x60);  // 4.36 V
  EXPECT_EQ(entity.current_option(), "4.36V");
}

TEST_F(Axp192Test, SelectKeepsTheRestOfTheRegister) {
  // The target voltage shares REG 33H with the charger enable, the termination
  // current and the charge current.
  this->bus_.poke(0x33, 0x97);

  AXP192Select entity;
  entity.set_parent(&this->axp_);
  entity.set_select_name("charge_termination_current");
  entity.traits.set_options_static(CHARGE_VOLTAGE_OPTIONS, 4);  // count is what matters here
  entity.setup();
  ASSERT_TRUE(entity.is_failed()) << "the option count must match the value table";

  AXP192Select termination;
  termination.set_parent(&this->axp_);
  termination.set_select_name("charge_termination_current");
  termination.traits.set_options_static(CHARGE_VOLTAGE_OPTIONS, 2);
  termination.setup();
  ASSERT_FALSE(termination.is_failed());

  termination.make_call().set_index(1).perform();
  EXPECT_EQ(this->bus_.read(0x33), 0x97) << "bit 4 was already set, so nothing changes";

  termination.make_call().set_index(0).perform();
  EXPECT_EQ(this->bus_.read(0x33), 0x87);
}

TEST_F(Axp192Test, SelectAppliesTheInitialOptionWithoutRewritingTheSameValue) {
  // REG 35H code 1 is already 3.0 V, so setup must not write.
  this->bus_.poke(0x35, 0x20);

  AXP192Select entity;
  entity.set_parent(&this->axp_);
  entity.set_select_name("backup_battery_voltage");
  entity.traits.set_options_static(BACKUP_BATTERY_OPTIONS, 3);
  entity.set_initial_option_index(1);
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  EXPECT_EQ(this->bus_.writes, 0u);
  EXPECT_EQ(entity.current_option(), "3.0V");
}

TEST_F(Axp192Test, SelectShowsNothingForACodeTheTableLeavesOut) {
  // Code 2 of the backup battery voltage repeats 3.0 V in the datasheet, so it is
  // not an option; the entity keeps whatever it showed before instead of
  // reporting a duplicate.
  this->bus_.poke(0x35, 0x40);

  AXP192Select entity;
  entity.set_parent(&this->axp_);
  entity.set_select_name("backup_battery_voltage");
  entity.traits.set_options_static(BACKUP_BATTERY_OPTIONS, 3);
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  EXPECT_FALSE(entity.has_state()) << "a code that is not an option must not be published";
}

TEST_F(Axp192Test, SelectFailsOnAnUnknownSetting) {
  AXP192Select entity;
  entity.set_parent(&this->axp_);
  entity.set_select_name("vbus_current");  // an ADC channel, not a setting
  entity.traits.set_options_static(CHARGE_VOLTAGE_OPTIONS, 4);
  entity.setup();

  EXPECT_TRUE(entity.is_failed());
}

}  // namespace esphome::axp192::testing
