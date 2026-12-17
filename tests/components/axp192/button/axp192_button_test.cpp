// Tests for the AXP192 one-shot control buttons. Living in this subdirectory
// also tells the unit test harness to compile the `button` platform.

#include <gtest/gtest.h>

#include "esphome/components/axp192/button/axp192_button.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

TEST_F(Axp192Test, PowerOffButtonWritesTheShutdownBit) {
  AXP192Button button;
  button.set_parent(&this->axp_);
  button.set_operation(axp192::ChipOperation::AXP192_CHIP_OPERATION_POWER_OFF);
  this->bus_.poke(0x32, 0x46);

  button.press();

  EXPECT_EQ(this->bus_.read(0x32), 0xC6) << "the battery monitor and N_OE settings must survive";
}

TEST_F(Axp192Test, ResetGaugeButtonClearsTheCounters) {
  AXP192Button button;
  button.set_parent(&this->axp_);
  button.set_operation(axp192::ChipOperation::AXP192_CHIP_OPERATION_RESET_GAUGE);
  this->bus_.poke(0xB8, 0x80);

  button.press();

  EXPECT_EQ(this->bus_.read(0xB8), 0xA0) << "the counter keeps running, only the totals are cleared";
}

}  // namespace esphome::axp192::testing
