#include <gtest/gtest.h>

#include "esphome/components/m5_unit_rollercan/switch/m5_unit_rollercan_switch.h"
#include "../roller_bus.h"

namespace esphome::m5_unit_rollercan::testing {

class M5UnitRollerCANSwitchTest : public ::testing::Test {
 protected:
  void SetUp() override {
    this->hub_.set_i2c_bus(&this->bus_);
    this->hub_.set_i2c_address(0x64);
    this->motor_.set_parent(&this->hub_);
    this->hub_.set_motor_switch(&this->motor_);
    this->stall_.set_parent(&this->hub_);
    this->stall_.set_restore_mode(switch_::SWITCH_RESTORE_DISABLED);
    this->hub_.set_stall_protection_switch(&this->stall_);
  }

  RollerBus bus_;
  M5UnitRollerCAN hub_;
  M5UnitRollerCANMotorSwitch motor_;
  M5UnitRollerCANStallProtectionSwitch stall_;
};

// A running motor is switched off when the board starts, unless restore_mode says otherwise
TEST_F(M5UnitRollerCANSwitchTest, RestoreModeSetsTheMotorAtBoot) {
  this->bus_.regs[REG_OUTPUT] = 1;
  this->motor_.set_restore_mode(switch_::SWITCH_ALWAYS_OFF);
  this->hub_.setup();
  EXPECT_EQ(this->bus_.regs[REG_OUTPUT], 0);
  EXPECT_FALSE(this->motor_.state);
}

TEST_F(M5UnitRollerCANSwitchTest, DisabledRestoreKeepsTheUnitsState) {
  this->bus_.regs[REG_OUTPUT] = 1;
  this->bus_.regs[REG_STALL_PROTECTION] = 1;
  this->motor_.set_restore_mode(switch_::SWITCH_RESTORE_DISABLED);
  this->hub_.setup();
  EXPECT_EQ(this->bus_.regs[REG_OUTPUT], 1);
  EXPECT_TRUE(this->motor_.state);
  EXPECT_TRUE(this->stall_.state);
}

// The restore state applies at boot only, not when the unit comes back after a dropout
TEST_F(M5UnitRollerCANSwitchTest, ReconnectKeepsTheMotorAsItIs) {
  this->motor_.set_restore_mode(switch_::SWITCH_ALWAYS_OFF);
  this->hub_.setup();
  this->motor_.turn_on();
  this->bus_.absent = true;
  this->hub_.update();
  this->bus_.absent = false;
  this->hub_.update();
  EXPECT_EQ(this->bus_.regs[REG_OUTPUT], 1);
  EXPECT_TRUE(this->motor_.state);
}

TEST_F(M5UnitRollerCANSwitchTest, SwitchesDriveTheUnit) {
  this->motor_.set_restore_mode(switch_::SWITCH_ALWAYS_OFF);
  this->hub_.setup();
  this->motor_.turn_on();
  EXPECT_EQ(this->bus_.regs[REG_OUTPUT], 1);
  EXPECT_TRUE(this->motor_.state);
  this->stall_.turn_on();
  EXPECT_EQ(this->bus_.regs[REG_STALL_PROTECTION], 1);
  EXPECT_TRUE(this->stall_.state);
}

// A stall switches the motor off on the unit; the switch follows at the next update
TEST_F(M5UnitRollerCANSwitchTest, MotorSwitchFollowsTheUnit) {
  this->motor_.set_restore_mode(switch_::SWITCH_ALWAYS_OFF);
  this->hub_.setup();
  this->motor_.turn_on();
  this->bus_.regs[REG_OUTPUT] = 0;
  this->hub_.update();
  EXPECT_FALSE(this->motor_.state);
}

TEST_F(M5UnitRollerCANSwitchTest, FailedWriteKeepsTheState) {
  this->motor_.set_restore_mode(switch_::SWITCH_ALWAYS_OFF);
  this->hub_.setup();
  this->bus_.absent = true;
  this->motor_.turn_on();
  EXPECT_FALSE(this->motor_.state);
  EXPECT_TRUE(this->hub_.status_has_warning());
}

}  // namespace esphome::m5_unit_rollercan::testing
