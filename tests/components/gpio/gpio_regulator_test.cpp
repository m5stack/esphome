// Tests for the GPIO regulator provider. The pin records what the regulator
// writes so the tests can check the boot policy without a real GPIO.

#include <gtest/gtest.h>

#include <cstdio>
#include <vector>

#include "esphome/components/gpio/regulator/gpio_regulator.h"

namespace esphome::gpio::testing {

class RecordingPin : public GPIOPin {
 public:
  void setup() override { this->setup_calls++; }
  void pin_mode(gpio::Flags flags) override {}
  gpio::Flags get_flags() const override { return gpio::Flags::FLAG_NONE; }
  bool digital_read() override { return this->level; }
  void digital_write(bool value) override {
    this->level = value;
    this->writes.push_back(value);
  }
  size_t dump_summary(char *buffer, size_t len) const override { return snprintf(buffer, len, "recording"); }
  bool is_internal() override { return this->internal; }

  bool level{true};
  bool internal{true};
  int setup_calls{0};
  std::vector<bool> writes;
};

TEST(GPIORegulatorTest, SetupWithoutBootOnDrivesThePinOff) {
  RecordingPin pin;
  GPIORegulator regulator;
  regulator.set_regulator_name("load_switch");
  regulator.set_pin(&pin);

  regulator.setup();

  ASSERT_FALSE(regulator.is_failed());
  EXPECT_EQ(pin.setup_calls, 1);
  ASSERT_FALSE(pin.writes.empty());
  EXPECT_FALSE(pin.level);
  EXPECT_FALSE(regulator.is_enabled());
}

TEST(GPIORegulatorTest, SetupWithBootOnDrivesThePinOn) {
  RecordingPin pin;
  GPIORegulator regulator;
  regulator.set_regulator_name("load_switch");
  regulator.set_pin(&pin);
  regulator.set_boot_on(true);

  regulator.setup();

  ASSERT_FALSE(regulator.is_failed());
  EXPECT_TRUE(pin.level);
  EXPECT_TRUE(regulator.is_enabled());
}

TEST(GPIORegulatorTest, AlwaysOnCannotBeSwitchedOff) {
  RecordingPin pin;
  GPIORegulator regulator;
  regulator.set_regulator_name("load_switch");
  regulator.set_pin(&pin);
  regulator.set_always_on(true);

  regulator.setup();
  ASSERT_TRUE(regulator.is_enabled());

  EXPECT_FALSE(regulator.disable());
  EXPECT_TRUE(pin.level);
  EXPECT_TRUE(regulator.is_enabled());
}

TEST(GPIORegulatorTest, BootOnCanBeSwitchedOffAndOnAgain) {
  RecordingPin pin;
  GPIORegulator regulator;
  regulator.set_regulator_name("load_switch");
  regulator.set_pin(&pin);
  regulator.set_boot_on(true);

  regulator.setup();
  ASSERT_TRUE(pin.level);

  EXPECT_TRUE(regulator.disable());
  EXPECT_FALSE(pin.level);
  EXPECT_FALSE(regulator.is_enabled());

  EXPECT_TRUE(regulator.enable());
  EXPECT_TRUE(pin.level);
  EXPECT_TRUE(regulator.is_enabled());
}

TEST(GPIORegulatorTest, AVoltageCannotBeSetOnAPlainSwitch) {
  RecordingPin pin;
  GPIORegulator regulator;
  regulator.set_pin(&pin);
  regulator.setup();

  EXPECT_FALSE(regulator.has_voltage_control());
  EXPECT_FALSE(regulator.set_voltage(3300));

  uint16_t millivolt = 0;
  EXPECT_FALSE(regulator.get_voltage(millivolt));
}

TEST(GPIORegulatorTest, BootOnInternalPinRunsBeforeTheBuses) {
  RecordingPin pin;
  GPIORegulator regulator;
  regulator.set_pin(&pin);
  regulator.set_boot_on(true);

  EXPECT_FLOAT_EQ(regulator.get_setup_priority(), setup_priority::POWER);
}

TEST(GPIORegulatorTest, BootOnExpanderPinWaitsForTheExpander) {
  RecordingPin pin;
  pin.internal = false;
  GPIORegulator regulator;
  regulator.set_pin(&pin);
  regulator.set_boot_on(true);

  EXPECT_FLOAT_EQ(regulator.get_setup_priority(), setup_priority::IO);
}

TEST(GPIORegulatorTest, MissingPinFailsSetup) {
  GPIORegulator regulator;
  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
}

}  // namespace esphome::gpio::testing
