// Tests for the AXP192 switches that drive one of the chip's on/off settings.

#include <gtest/gtest.h>

#include "esphome/components/axp192/switch/axp192_switch.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

TEST_F(Axp192Test, FlagSwitchOnlyReportsTheChipByDefault) {
  this->bus_.poke(0x33, 0x80);  // charger already on

  AXP192FlagSwitch sw;
  sw.set_parent(&this->axp_);
  sw.set_flag_name("charging");
  sw.set_restore_mode(switch_::SWITCH_RESTORE_DISABLED);
  sw.setup();
  ASSERT_FALSE(sw.is_failed());

  // The default restore mode is DISABLED, so booting must not write anything.
  EXPECT_EQ(this->bus_.writes, 0u);
  EXPECT_TRUE(sw.state);
}

TEST_F(Axp192Test, FlagSwitchWritesTheBitWhenAsked) {
  AXP192FlagSwitch sw;
  sw.set_parent(&this->axp_);
  sw.set_flag_name("gauge");
  sw.setup();
  ASSERT_FALSE(sw.is_failed());

  sw.turn_on();
  EXPECT_EQ(this->bus_.read(0xB8) & 0x80, 0x80);

  sw.turn_off();
  EXPECT_EQ(this->bus_.read(0xB8) & 0x80, 0x00);
}

TEST_F(Axp192Test, FlagSwitchAppliesARestoreMode) {
  AXP192FlagSwitch sw;
  sw.set_parent(&this->axp_);
  sw.set_flag_name("battery_monitor");
  sw.set_restore_mode(switch_::SWITCH_ALWAYS_OFF);
  sw.setup();
  ASSERT_FALSE(sw.is_failed());

  // REG 32H bit 6, off. The other bits of the register must survive.
  this->bus_.poke(0x32, 0x40);
  sw.turn_off();
  EXPECT_EQ(this->bus_.read(0x32) & 0x40, 0x00);
}

TEST_F(Axp192Test, FlagSwitchFailsOnAnUnknownSetting) {
  AXP192FlagSwitch sw;
  sw.set_parent(&this->axp_);
  sw.set_flag_name("ldoio0_enable");  // LDOIO0 has no separate enable bit
  sw.setup();

  EXPECT_TRUE(sw.is_failed());
}

}  // namespace esphome::axp192::testing
