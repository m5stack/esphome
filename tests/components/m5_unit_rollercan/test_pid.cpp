#include <gtest/gtest.h>
#include <cmath>
#include <limits>
#include "esphome/components/m5_unit_rollercan/m5_unit_rollercan.h"
#include "esphome/components/m5_unit_rollercan/number/m5_unit_rollercan_number.h"
#include "esphome/components/m5_unit_rollercan/button/m5_unit_rollercan_button.h"
#include "roller_bus.h"

namespace esphome::m5_unit_rollercan::testing {

class PidTestNumber final : public M5UnitRollerCANPIDNumber {
 public:
  using M5UnitRollerCANPIDNumber::M5UnitRollerCANPIDNumber;
  using M5UnitRollerCANPIDNumber::control;
};

class PidTestButton final : public M5UnitRollerCANRestorePIDButton {
 public:
  using M5UnitRollerCANRestorePIDButton::press_action;
};

class RollerPidTest : public ::testing::Test {
 protected:
  void SetUp() override {
    bus_.regs[REG_FIRMWARE_VERSION] = 1;
    hub_.set_i2c_bus(&bus_);
    hub_.set_i2c_address(0x64);
    for (uint8_t i = 0; i < 6; i++) {
      const uint8_t reg = (i < 3 ? REG_SPEED_PID : REG_POSITION_PID) + (i % 3) * 4;
      numbers_[i].set_parent(&hub_);
      hub_.add_pid_number(reg, &numbers_[i]);
      bus_.set_i32(reg, (i + 1) * 100);
    }
    hub_.set_pid_result_text_sensor(&result_);
    hub_.setup();
    ASSERT_TRUE(bus_.writes.empty());
  }
  void expect_light_() {
    for (uint8_t i = 0; i < 6; i++) {
      const uint8_t reg = (i < 3 ? REG_SPEED_PID : REG_POSITION_PID) + (i % 3) * 4;
      const int32_t value = i % 3 == 0 ? 1500000 : i % 3 == 2 ? 40000000 : i < 3 ? 100000 : 30;
      EXPECT_EQ(bus_.get_i32(reg), value);
      EXPECT_FLOAT_EQ(numbers_[i].state, value / (i % 3 == 1 ? 10000000.0f : 100000.0f));
    }
  }
  RollerBus bus_;
  M5UnitRollerCAN hub_;
  PidTestNumber numbers_[6] = {PidTestNumber(REG_SPEED_PID),        PidTestNumber(REG_SPEED_PID + 4),
                               PidTestNumber(REG_SPEED_PID + 8),    PidTestNumber(REG_POSITION_PID),
                               PidTestNumber(REG_POSITION_PID + 4), PidTestNumber(REG_POSITION_PID + 8)};
  text_sensor::TextSensor result_;
};

TEST_F(RollerPidTest, NumberEntityUsesVerifiedReadback) {
  this->numbers_[0].control(22.5f);
  EXPECT_EQ(this->bus_.get_i32(REG_SPEED_PID), 2250000);
  EXPECT_FLOAT_EQ(this->numbers_[0].state, 22.5f);
  EXPECT_EQ(this->result_.state, "PID write verified");
}

TEST_F(RollerPidTest, NumberEntityDoesNotPublishRejectedValue) {
  const float before = this->numbers_[0].state;
  this->bus_.regs[REG_OUTPUT] = 1;
  this->numbers_[0].control(22.5f);
  EXPECT_TRUE(this->bus_.writes.empty());
  EXPECT_FLOAT_EQ(this->numbers_[0].state, before);
}

TEST_F(RollerPidTest, NumberEntityDoesNotPublishUnverifiedValue) {
  const float before = this->numbers_[0].state;
  this->bus_.ignore_pid = REG_SPEED_PID;
  this->numbers_[0].control(22.5f);
  EXPECT_FLOAT_EQ(this->numbers_[0].state, before);
  EXPECT_EQ(this->result_.state, "PID readback mismatch; select User-Def (restore may be partial)");
}

TEST_F(RollerPidTest, ButtonEntityRestoresWithoutStartingMotor) {
  PidTestButton button;
  button.set_parent(&this->hub_);
  button.press_action();
  this->expect_light_();
  EXPECT_EQ(this->bus_.regs[REG_OUTPUT], 0);
  ASSERT_EQ(this->bus_.writes.size(), 2);
  EXPECT_EQ(this->result_.state, "Light-load PID verified");
}

TEST_F(RollerPidTest, RestoreBothLoopsPublishesActualDefaults) {
  EXPECT_TRUE(hub_.restore_pid());
  expect_light_();
  EXPECT_EQ(result_.state, "Light-load PID verified");
  ASSERT_EQ(bus_.writes.size(), 2);
  EXPECT_EQ(bus_.writes[0].reg, 0x70);
  EXPECT_EQ(bus_.writes[1].reg, 0xA0);
  for (const auto &write : bus_.writes)
    EXPECT_EQ(write.size, 12);
}

TEST_F(RollerPidTest, SingleEditsPreserveOtherCoefficientsAndRestoreResetsThem) {
  EXPECT_TRUE(hub_.restore_pid());
  const float values[] = {22.5f, 0.0000001f, 600.0f, 18.0f, 0.000003f, 555.0f};
  for (uint8_t i = 0; i < 6; i++) {
    const uint8_t reg = (i < 3 ? REG_SPEED_PID : REG_POSITION_PID) + (i % 3) * 4;
    const auto before = bus_.regs;
    EXPECT_TRUE(hub_.write_pid(reg, values[i]));
    EXPECT_EQ(bus_.writes.back().reg, reg);
    EXPECT_EQ(bus_.writes.back().size, 4);
    EXPECT_FLOAT_EQ(numbers_[i].state, values[i]);
    for (size_t j = 0; j < before.size(); j++) {
      if (j < reg || j >= reg + 4) {
        EXPECT_EQ(before[j], bus_.regs[j]);
      }
    }
  }
  EXPECT_TRUE(hub_.restore_pid());
  expect_light_();
}

TEST_F(RollerPidTest, RunningOutputOrFaultRejectsWrites) {
  for (auto reg : {REG_OUTPUT, REG_SYSTEM_STATUS, REG_ERROR_CODE}) {
    bus_.regs[reg] = 1;
    EXPECT_FALSE(hub_.restore_pid());
    EXPECT_FALSE(hub_.write_pid(REG_SPEED_PID, 15));
    EXPECT_TRUE(bus_.writes.empty());
    EXPECT_EQ(result_.state, "Disable motor and clear faults before PID changes");
    bus_.regs[reg] = 0;
  }
}

TEST_F(RollerPidTest, FailedSafetyReadRejectsWritesAndReconnects) {
  bus_.fail_read = REG_OUTPUT;
  EXPECT_FALSE(hub_.restore_pid());
  EXPECT_TRUE(bus_.writes.empty());
  EXPECT_TRUE(hub_.status_has_warning());
  bus_.fail_read = -1;
  hub_.update();
  EXPECT_FALSE(hub_.status_has_warning());
  EXPECT_TRUE(hub_.restore_pid());
}

TEST_F(RollerPidTest, FailedPrereadRejectsSingleEdit) {
  bus_.fail_read = REG_SPEED_PID;
  EXPECT_FALSE(hub_.write_pid(REG_SPEED_PID, 15));
  EXPECT_TRUE(bus_.writes.empty());
}

TEST_F(RollerPidTest, PresetMismatchPublishesActualNotRequestedValues) {
  bus_.ignore_pid = REG_SPEED_PID;
  const float before = numbers_[0].state;
  EXPECT_FALSE(hub_.write_pid(REG_SPEED_PID, 15));
  EXPECT_FLOAT_EQ(numbers_[0].state, before);
  EXPECT_NE(result_.state.find("PID readback mismatch"), std::string::npos);
  EXPECT_FALSE(hub_.restore_pid());
  EXPECT_EQ(bus_.get_i32(REG_POSITION_PID), 400);
}

TEST_F(RollerPidTest, PartialRestoreDoesNotClaimSuccessOrRollBack) {
  bus_.fail_write = REG_POSITION_PID;
  EXPECT_FALSE(hub_.restore_pid());
  EXPECT_EQ(bus_.get_i32(REG_SPEED_PID), 1500000);
  EXPECT_EQ(bus_.get_i32(REG_POSITION_PID), 400);
  EXPECT_NE(result_.state.find("partial"), std::string::npos);
  EXPECT_EQ(bus_.writes.size(), 2);
}

TEST_F(RollerPidTest, FailedReadbackDoesNotClaimSuccess) {
  bus_.fail_read = REG_SPEED_PID;
  EXPECT_FALSE(hub_.restore_pid());
  EXPECT_EQ(bus_.writes.size(), 1);
  EXPECT_NE(result_.state.find("I2C error"), std::string::npos);
}

TEST_F(RollerPidTest, VerifiesWholeGroupNotOnlyEditedCoefficient) {
  bus_.corrupt_read = REG_SPEED_PID;
  EXPECT_FALSE(hub_.write_pid(REG_SPEED_PID, 15));
  EXPECT_NE(result_.state.find("mismatch"), std::string::npos);
}

TEST_F(RollerPidTest, RejectsInvalidRegisterNegativeNonfiniteAndOverflow) {
  for (float value : {-1.0f, NAN, INFINITY, 50000.0f})
    EXPECT_FALSE(hub_.write_pid(REG_SPEED_PID, value));
  for (uint8_t reg : {uint8_t(0), uint8_t(0x71), uint8_t(0x7C), uint8_t(0xA9), uint8_t(0xF0)})
    EXPECT_FALSE(hub_.write_pid(reg, 1));
  EXPECT_TRUE(bus_.writes.empty());
}

TEST_F(RollerPidTest, PollingReadsChangedPidWithoutWritingOrSaving) {
  bus_.set_i32(REG_POSITION_PID + 4, 71);
  hub_.update();
  EXPECT_FLOAT_EQ(numbers_[4].state, 0.0000071f);
  EXPECT_TRUE(bus_.writes.empty());
  EXPECT_TRUE(hub_.restore_pid());
  for (const auto &write : bus_.writes) {
    EXPECT_NE(write.reg, REG_OUTPUT);
    EXPECT_NE(write.reg, 0xF0);
  }
}

TEST_F(RollerPidTest, SeparateHubsDoNotSharePidState) {
  RollerBus other_bus;
  M5UnitRollerCAN other;
  other.set_i2c_bus(&other_bus);
  other.setup();
  EXPECT_TRUE(hub_.restore_pid());
  EXPECT_TRUE(other_bus.writes.empty());
  EXPECT_EQ(other_bus.get_i32(REG_SPEED_PID), 0);
}

}  // namespace esphome::m5_unit_rollercan::testing
