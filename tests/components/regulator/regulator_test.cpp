// Tests for the shared regulator policy and the regulator registry. A mock
// provider records the order of the calls the base class makes, so the tests do
// not depend on a bus or a pin.

#include <gtest/gtest.h>

#include <cstdio>
#include <string>
#include <vector>

#include "esphome/components/regulator/regulator.h"

namespace esphome::regulator::testing {

class MockRegulator : public Regulator {
 public:
  explicit MockRegulator(const char *name) { this->set_regulator_name(name); }

  void set_voltage_control(uint16_t min_mv, uint16_t max_mv) { this->set_supported_voltage_range_(min_mv, max_mv); }

  bool is_enabled() override { return this->enabled; }

  std::vector<std::string> calls;
  bool enabled{false};
  bool fail_init{false};
  bool fail_write{false};
  uint16_t voltage{0};

 protected:
  bool init_regulator_() override {
    this->calls.emplace_back("init");
    return !this->fail_init;
  }
  bool enable_hw_() override {
    this->calls.emplace_back("enable");
    this->enabled = true;
    return true;
  }
  bool disable_hw_() override {
    this->calls.emplace_back("disable");
    this->enabled = false;
    return true;
  }
  bool write_voltage_(uint16_t millivolt) override {
    char entry[16];
    snprintf(entry, sizeof(entry), "voltage:%u", static_cast<unsigned>(millivolt));
    this->calls.emplace_back(entry);
    if (this->fail_write)
      return false;
    this->voltage = millivolt;
    return true;
  }
  bool read_voltage_(uint16_t &millivolt) override {
    millivolt = this->voltage;
    return true;
  }
};

TEST(RegulatorTest, SetupAppliesTheVoltageBeforeEnabling) {
  MockRegulator regulator("mock");
  regulator.set_voltage_control(1800, 3300);
  regulator.set_startup_voltage(2800);
  regulator.set_boot_on(true);

  regulator.setup();

  ASSERT_FALSE(regulator.is_failed());
  EXPECT_EQ(regulator.voltage, 2800);
  EXPECT_TRUE(regulator.is_enabled());
  ASSERT_EQ(regulator.calls.size(), 3u);
  EXPECT_EQ(regulator.calls[0], "init");
  EXPECT_EQ(regulator.calls[1], "voltage:2800");
  EXPECT_EQ(regulator.calls[2], "enable");
}

TEST(RegulatorTest, SetupOnlySetsTheVoltageWithoutBootOn) {
  MockRegulator regulator("mock");
  regulator.set_voltage_control(1800, 3300);
  regulator.set_startup_voltage(2800);

  regulator.setup();

  ASSERT_FALSE(regulator.is_failed());
  EXPECT_EQ(regulator.voltage, 2800);
  EXPECT_FALSE(regulator.is_enabled());
  ASSERT_EQ(regulator.calls.size(), 2u);
  EXPECT_EQ(regulator.calls[0], "init");
  EXPECT_EQ(regulator.calls[1], "voltage:2800");
}

TEST(RegulatorTest, AlwaysOnEnablesAtBootAndRefusesToSwitchOff) {
  MockRegulator regulator("mock");
  regulator.set_always_on(true);

  regulator.setup();

  EXPECT_TRUE(regulator.is_enabled());
  EXPECT_FALSE(regulator.disable());
  EXPECT_TRUE(regulator.is_enabled());
}

TEST(RegulatorTest, BootOnCanBeSwitchedOffLater) {
  MockRegulator regulator("mock");
  regulator.set_boot_on(true);

  regulator.setup();
  EXPECT_TRUE(regulator.is_enabled());

  EXPECT_TRUE(regulator.disable());
  EXPECT_FALSE(regulator.is_enabled());
}

TEST(RegulatorTest, StartupVoltageOutsideTheHardwareRangeFailsSetup) {
  MockRegulator regulator("mock");
  regulator.set_voltage_control(1800, 3300);
  regulator.set_startup_voltage(5000);

  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
  EXPECT_FALSE(regulator.is_enabled());
  EXPECT_EQ(regulator.voltage, 0);
}

TEST(RegulatorTest, StartupVoltageOutsideTheConfiguredRangeFailsSetup) {
  MockRegulator regulator("mock");
  regulator.set_voltage_control(500, 3400);
  regulator.set_min_voltage(2000);
  regulator.set_max_voltage(3000);
  regulator.set_startup_voltage(1800);

  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
  EXPECT_EQ(regulator.voltage, 0);
}

TEST(RegulatorTest, ConfiguredRangeOutsideTheHardwareWindowFailsSetup) {
  MockRegulator regulator("mock");
  regulator.set_voltage_control(1800, 3300);
  regulator.set_min_voltage(4000);
  regulator.set_max_voltage(5000);

  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
}

TEST(RegulatorTest, FailedVoltageWriteFailsSetup) {
  MockRegulator regulator("mock");
  regulator.set_voltage_control(1800, 3300);
  regulator.set_startup_voltage(2800);
  regulator.set_boot_on(true);
  regulator.fail_write = true;

  regulator.setup();

  EXPECT_TRUE(regulator.is_failed());
  EXPECT_FALSE(regulator.is_enabled());
}

TEST(RegulatorTest, ARegulatorWithoutVoltageControlRejectsVoltage) {
  MockRegulator regulator("mock");

  EXPECT_FALSE(regulator.has_voltage_control());
  EXPECT_FALSE(regulator.set_voltage(3300));

  uint16_t millivolt = 0;
  EXPECT_FALSE(regulator.get_voltage(millivolt));
}

TEST(RegulatorTest, VoltageLimitsIntersectTheHardwareWindowAndTheConfig) {
  MockRegulator regulator("mock");
  regulator.set_voltage_control(500, 3400);
  regulator.set_min_voltage(1800);
  regulator.set_max_voltage(3000);

  uint16_t min_mv = 0;
  uint16_t max_mv = 0;

  ASSERT_TRUE(regulator.get_voltage_limits(min_mv, max_mv));
  EXPECT_EQ(min_mv, 1800);
  EXPECT_EQ(max_mv, 3000);
}

TEST(RegulatorTest, BasePriorityIsAfterTheBuses) {
  MockRegulator regulator("mock");

  EXPECT_FLOAT_EQ(regulator.get_setup_priority(), setup_priority::HARDWARE);
}

// The registry keeps raw pointers, so the registered object has static
// lifetime here just like a generated component would have.
static MockRegulator REGISTERED("registered_mock");

TEST(RegulatorTest, RegistryFindsARegulatorByItsConfigurationId) {
  RegulatorCore::register_regulator(&REGISTERED);

  EXPECT_EQ(RegulatorCore::find_regulator("registered_mock"), &REGISTERED);
  EXPECT_EQ(RegulatorCore::find_regulator("missing"), nullptr);
  EXPECT_EQ(RegulatorCore::find_regulator(nullptr), nullptr);
}

TEST(RegulatorTest, RegisteringTheSameRegulatorTwiceKeepsOneEntry) {
  RegulatorCore::register_regulator(&REGISTERED);
  RegulatorCore::register_regulator(&REGISTERED);

  EXPECT_EQ(RegulatorCore::get_regulator_count(), 1u);
  EXPECT_EQ(RegulatorCore::find_regulator("registered_mock"), &REGISTERED);
}

}  // namespace esphome::regulator::testing
