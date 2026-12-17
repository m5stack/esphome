// Tests for the AXP192 rail outputs. Living in this subdirectory also tells
// the unit test harness to compile the `output` platform of this component.

#include <gtest/gtest.h>

#include "esphome/components/axp192/output/axp192_output.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

namespace {

constexpr uint8_t OUTPUT_CONTROL_REG = 0x12;

void configure(AXP192FloatOutput &out, axp_base::AxpComponent *parent, const char *rail, uint16_t min_voltage,
               uint16_t max_voltage) {
  out.set_parent(parent);
  out.set_rail_name(rail);
  out.set_min_voltage(min_voltage);
  out.set_max_voltage(max_voltage);
}

}  // namespace

TEST_F(Axp192Test, OutputMapsTheLevelOntoTheVoltageRange) {
  AXP192FloatOutput out;
  configure(out, &this->axp_, "DCDC3", 2800, 3300);
  out.setup();
  ASSERT_FALSE(out.is_failed());

  // 2.8 to 3.3 V on 25 mV steps: full level is the top of the range.
  out.set_level(1.0f);
  EXPECT_EQ(this->bus_.read(OUTPUT_CONTROL_REG) & 0x02, 0x02);
  EXPECT_EQ(this->bus_.read(0x27) & 0x7F, 104);  // 3300 mV

  out.set_level(0.5f);
  EXPECT_EQ(this->bus_.read(0x27) & 0x7F, 94);  // 3050 mV, an exact step

  out.set_level(0.01f);
  EXPECT_EQ(this->bus_.read(0x27) & 0x7F, 84);  // 2800 mV
}

TEST_F(Axp192Test, OutputTurnsTheRailOffAtZero) {
  AXP192FloatOutput out;
  configure(out, &this->axp_, "DCDC3", 2800, 3300);
  out.setup();
  ASSERT_FALSE(out.is_failed());

  this->bus_.poke(OUTPUT_CONTROL_REG, 0x02);
  out.set_level(0.0f);

  // A rail parked at its lowest voltage is still lit, so zero switches it off.
  EXPECT_EQ(this->bus_.read(OUTPUT_CONTROL_REG) & 0x02, 0);

  // The set point stays where it was, so the next level comes back at once.
  out.set_level(1.0f);
  EXPECT_EQ(this->bus_.read(OUTPUT_CONTROL_REG) & 0x02, 0x02);
}

TEST_F(Axp192Test, OutputSetsTheVoltageBeforeEnablingTheRail) {
  AXP192FloatOutput out;
  configure(out, &this->axp_, "LDO2", 2000, 3000);
  out.setup();
  ASSERT_FALSE(out.is_failed());

  // LDO2 keeps its set point in REG 28H bits 7:4.
  this->bus_.poke(OUTPUT_CONTROL_REG, 0x00);
  this->bus_.poke(0x28, 0x30);  // 2.1 V left behind by something else

  out.set_level(1.0f);

  EXPECT_EQ(this->bus_.read(0x28) & 0xF0, 0xC0);  // 3000 mV
  EXPECT_EQ(this->bus_.read(OUTPUT_CONTROL_REG) & 0x04, 0x04);
}

TEST_F(Axp192Test, OutputSkipsARepeatedLevel) {
  AXP192FloatOutput out;
  configure(out, &this->axp_, "DCDC3", 2800, 3300);
  out.setup();
  ASSERT_FALSE(out.is_failed());

  out.set_level(0.6f);
  const uint8_t first = this->bus_.read(0x27);

  // FloatOutput drops a level it has already applied, so a light fading through
  // the same value does not talk to the bus again.
  out.set_level(0.6f);
  EXPECT_EQ(this->bus_.read(0x27), first);
}

TEST_F(Axp192Test, OutputFailsWhenTheRangeHoldsTooFewVoltages) {
  AXP192FloatOutput out;
  // 2.95 to 3.05 V on an LDO with 100 mV steps holds just 3.0 V, which cannot
  // be dimmed at all.
  configure(out, &this->axp_, "LDO2", 2950, 3050);
  out.setup();

  EXPECT_TRUE(out.is_failed());
}

TEST_F(Axp192Test, OutputFailsWhenTheRangeIsInverted) {
  AXP192FloatOutput out;
  configure(out, &this->axp_, "LDO2", 3000, 2000);
  out.setup();

  EXPECT_TRUE(out.is_failed());
}

TEST_F(Axp192Test, OutputFailsOnARailWithoutVoltageControl) {
  AXP192FloatOutput out;
  configure(out, &this->axp_, "EXTEN", 2000, 3000);
  out.setup();

  EXPECT_TRUE(out.is_failed());
}

TEST_F(Axp192Test, OutputFailsOnAnUnknownRail) {
  AXP192FloatOutput out;
  configure(out, &this->axp_, "DCDC9", 2800, 3300);
  out.setup();

  EXPECT_TRUE(out.is_failed());
  out.set_level(1.0f);
  EXPECT_EQ(this->bus_.read(OUTPUT_CONTROL_REG) & 0x02, 0);
}

TEST_F(Axp192Test, OutputLeavesTheRailOffWhenTheVoltageWriteFails) {
  AXP192FloatOutput out;
  configure(out, &this->axp_, "DCDC3", 2800, 3300);
  out.setup();
  ASSERT_FALSE(out.is_failed());

  this->bus_.failure = i2c::ERROR_TIMEOUT;
  out.set_level(1.0f);

  // There is no point switching a rail on at whatever voltage it happens to
  // hold, so the rail stays off when the set point could not be written.
  EXPECT_EQ(this->bus_.read(OUTPUT_CONTROL_REG) & 0x02, 0);
}

TEST_F(Axp192Test, OutputDrivesLdoio0ThroughTheGpioFunctionField) {
  AXP192FloatOutput out;
  configure(out, &this->axp_, "LDOIO0", 1800, 3300);
  out.setup();
  ASSERT_FALSE(out.is_failed());

  out.set_level(1.0f);

  // REG 90H selects GPIO0's function: 010 is the LDO, and the level sits in
  // REG 91H bits 7:4.
  EXPECT_EQ(this->bus_.read(0x90) & 0x07, 0x02);
  EXPECT_EQ(this->bus_.read(0x91) & 0xF0, 0xF0);
}

}  // namespace esphome::axp192::testing
