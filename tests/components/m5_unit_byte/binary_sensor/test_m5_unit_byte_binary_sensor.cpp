#include <gtest/gtest.h>

#include "esphome/components/m5_unit_byte/m5_unit_byte.h"
#include "esphome/core/application.h"
#include "../byte_bus.h"

namespace esphome::m5_unit_byte::testing {

class M5UnitByteBinarySensorTest : public ::testing::Test {
 protected:
  void SetUp() override { this->bus_.regs[REG_FIRMWARE_VERSION] = 1; }

  void attach_(M5UnitByte &device) {
    device.set_i2c_bus(&this->bus_);
    device.set_i2c_address(0x46);
    device.set_channel_binary_sensor(3, &this->channel_3_);
    device.set_channel_binary_sensor(4, &this->channel_4_);
  }

  void run_loop_(M5UnitByte &device) {
    LoopBlockingGuard clock{nullptr, nullptr, 1000};
    device.loop();
  }

  ByteBus bus_;
  binary_sensor::BinarySensor channel_3_;
  binary_sensor::BinarySensor channel_4_;
};

TEST_F(M5UnitByteBinarySensorTest, ByteSwitchIsOnWhileItsBitIsSet) {
  M5UnitByte device{false};
  this->attach_(device);
  this->bus_.regs[REG_STATUS] = 0x08;
  device.setup();
  EXPECT_TRUE(this->channel_3_.state);
  EXPECT_FALSE(this->channel_4_.state);
  this->bus_.regs[REG_STATUS] = 0x18;
  this->run_loop_(device);
  EXPECT_TRUE(this->channel_4_.state);
}

TEST_F(M5UnitByteBinarySensorTest, ByteButtonIsPressedWhileItsBitIsClear) {
  M5UnitByte device{true};
  this->attach_(device);
  this->bus_.regs[REG_STATUS] = 0xFF;
  device.setup();
  EXPECT_FALSE(this->channel_3_.state);
  this->bus_.regs[REG_STATUS] = 0xF7;
  this->run_loop_(device);
  EXPECT_TRUE(this->channel_3_.state);
  EXPECT_FALSE(this->channel_4_.state);
}

TEST_F(M5UnitByteBinarySensorTest, ReadFailureSetsAWarningUntilTheNextRead) {
  M5UnitByte device{false};
  this->attach_(device);
  device.setup();
  this->bus_.absent = true;
  this->run_loop_(device);
  EXPECT_TRUE(device.status_has_warning());
  this->bus_.absent = false;
  this->bus_.regs[REG_STATUS] = 0x10;
  this->run_loop_(device);
  EXPECT_FALSE(device.status_has_warning());
  EXPECT_TRUE(this->channel_4_.state);
}

}  // namespace esphome::m5_unit_byte::testing
