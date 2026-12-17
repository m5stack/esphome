// Tests for the AXP192 rail switches.

#include <gtest/gtest.h>

#include "esphome/components/axp192/switch/axp192_switch.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

TEST_F(Axp192Test, RailSwitchWritesTheEnableBit) {
  AXP192Switch sw;
  sw.set_parent(&this->axp_);
  sw.set_rail_name("LDO3");
  sw.setup();
  ASSERT_FALSE(sw.is_failed());

  sw.turn_on();
  EXPECT_EQ(this->bus_.read(0x12) & 0x08, 0x08);

  sw.turn_off();
  EXPECT_EQ(this->bus_.read(0x12) & 0x08, 0x00);
}

TEST_F(Axp192Test, RailSwitchFailsOnAnUnknownRail) {
  AXP192Switch sw;
  sw.set_parent(&this->axp_);
  sw.set_rail_name("ALDO1");  // an AXP2101 rail
  sw.setup();

  EXPECT_TRUE(sw.is_failed());
}

TEST_F(Axp192Test, RailSwitchRestoresTheConfiguredState) {
  AXP192Switch sw;
  sw.set_parent(&this->axp_);
  sw.set_rail_name("LDO2");
  sw.set_restore_mode(switch_::SWITCH_ALWAYS_ON);
  sw.setup();
  ASSERT_FALSE(sw.is_failed());

  EXPECT_TRUE(sw.state);
  EXPECT_EQ(this->bus_.read(0x12) & 0x04, 0x04);
}

TEST_F(Axp192Test, RailSwitchReportsTheChipWhenTheWriteFails) {
  AXP192Switch sw;
  sw.set_parent(&this->axp_);
  sw.set_rail_name("DCDC1");
  sw.setup();
  ASSERT_FALSE(sw.is_failed());

  this->bus_.failure = i2c::ERROR_TIMEOUT;
  sw.turn_on();

  // Publishing a guess would be worse than keeping the last known state.
  EXPECT_FALSE(sw.state);
}

}  // namespace esphome::axp192::testing
