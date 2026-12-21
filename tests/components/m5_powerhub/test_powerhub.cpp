#include "esphome/components/m5_powerhub/battery_estimator.h"
#include <gtest/gtest.h>
#include "esphome/components/m5_powerhub/powerhub.h"

namespace esphome::m5_powerhub::testing {
TEST(PowerHub, UnifiedBatteryLevel) {
  BatteryEstimator battery;
  EXPECT_EQ(battery.sample(6500, 0, 0, 0, 0), 0);
  EXPECT_EQ(battery.sample(7415, 0, 100, 0, 0), 50);
  EXPECT_EQ(battery.sample(8200, 0, 200, 0, 0), 100);
  EXPECT_EQ(battery.sample(8400, 0, 300, 0, 0), 100);
}

TEST(PowerHub, BatteryProfile) {
  BatteryEstimator battery;
  EXPECT_TRUE(std::isnan(battery.sample(0, 0, 0, 0, 0)));
  EXPECT_EQ(battery.sample(7500, 1000, 1000, 0, 100), 50);
  EXPECT_EQ(battery.sample(7700, -1000, 2000, 0, 100), 50);
  EXPECT_TRUE(std::isnan(battery.sample(9000, 0, 3000, 0, 0)));
  EXPECT_EQ(battery.sample(8400, 0, 4000, 0, 0), 100);
  EXPECT_EQ(battery.sample(6000, 0, 5000, 0, 0), 0);
  EXPECT_EQ(BatteryEstimator::percentage(7904), 74);
}
TEST(PowerHub, BatteryIntegrationAndGap) {
  BatteryEstimator battery;
  EXPECT_EQ(battery.sample(7600, 3600, 0, 2000, 0), 50);
  EXPECT_EQ(battery.sample(7600, 3600, 20000, 2000, 0), 49);
  EXPECT_EQ(battery.sample(7600, 3600, 90000, 2000, 0), 50);
  EXPECT_EQ(battery.sample(7600, -3600, 100000, 2000, 0), 50);
  EXPECT_EQ(battery.sample(7600, -3600, 120000, 2000, 0), 51);
}
TEST(PowerHub, MeterSignedness) {
  constexpr uint8_t voltage[]{0xA0, 0x8C};
  constexpr uint8_t current[]{0xC0, 0xE0};
  EXPECT_EQ(decode_meter(voltage, false), 36000);
  EXPECT_EQ(decode_meter(current, true), -8000);
}

TEST(PowerHub, MeterRegisterOffsets) {
  MeterRegisters meters{};
  for (size_t i = 0; i < 12; ++i) {
    meters.data[2 * i] = i;
    meters.data[2 * i + 1] = 0xFF;
  }
  for (int i = 0; i < 12; ++i)
    EXPECT_EQ(meters.value(i), (i % 2 == 0 ? 65280 : -256) + i);
}

TEST(PowerHub, LimitEncoding) {
  EXPECT_EQ(current_code(3000, 13), 0);
  EXPECT_EQ(current_code(3000, 1000), 76);
  EXPECT_EQ(current_code(3000, 3304), 255);
}

TEST(PowerHub, PowerBudget) {
  for (uint32_t mv = 3000; mv <= 20000; mv += 20) {
    auto steps = current_code(mv, 3304) + 1U;
    EXPECT_LE(mv * steps * 400U, 620000000U);
    if (steps < 256)
      EXPECT_GT(mv * (steps + 1U) * 400U, 620000000U);
  }
}

class ProbeBus final : public i2c::I2CBus {
 public:
  i2c::ErrorCode write_readv(uint8_t address, const uint8_t *data, size_t size, uint8_t *out, size_t len) override {
    EXPECT_EQ(address, 0x50);
    if (size != 1 || data[0] != 0xFF || len != 1) {
      ADD_FAILURE() << "Unexpected bus operation during startup";
      return i2c::ERROR_UNKNOWN;
    }
    out[0] = this->reported_address;
    return i2c::ERROR_OK;
  }
  uint8_t reported_address{0x50};
};

TEST(PowerHub, StartupPreservesRegisters) {
  ProbeBus bus;
  PowerHub hub;
  hub.set_i2c_bus(&bus);
  hub.set_i2c_address(0x50);
  hub.setup();
  EXPECT_FALSE(hub.is_failed());
}

TEST(PowerHub, RejectsWrongAddress) {
  ProbeBus bus;
  bus.reported_address = 0x51;
  PowerHub hub;
  hub.set_i2c_bus(&bus);
  hub.set_i2c_address(0x50);
  hub.setup();
  EXPECT_TRUE(hub.is_failed());
  EXPECT_FALSE(hub.set_byte(0x24, 1));
}
}  // namespace esphome::m5_powerhub::testing
