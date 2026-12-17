#include <gtest/gtest.h>

#include "esphome/components/m5_unit_byte/m5_unit_byte.h"
#include "esphome/core/application.h"
#include "byte_bus.h"

namespace esphome::m5_unit_byte::testing {

class M5UnitByteTest : public ::testing::Test {
 protected:
  void SetUp() override { this->bus_.regs[REG_FIRMWARE_VERSION] = 1; }

  void attach_(M5UnitByte &device) {
    device.set_i2c_bus(&this->bus_);
    device.set_i2c_address(0x46);
  }

  void run_loop_(M5UnitByte &device) {
    LoopBlockingGuard clock{nullptr, nullptr, 1000};
    device.loop();
  }

  ByteBus bus_;
};

TEST_F(M5UnitByteTest, MissingUnitFailsSetup) {
  M5UnitByte device{false};
  this->attach_(device);
  this->bus_.absent = true;
  device.setup();
  EXPECT_TRUE(device.is_failed());
}

TEST_F(M5UnitByteTest, LedsAreLeftAloneWithoutLedSettings) {
  M5UnitByte device{false};
  this->attach_(device);
  this->bus_.regs[REG_LED_MODE] = LED_MODE_AUTOMATIC;
  device.setup();
  EXPECT_FALSE(device.is_failed());
  EXPECT_TRUE(this->bus_.writes.empty());
}

TEST_F(M5UnitByteTest, ByteSwitchShowsOnColorWhileStatusBitIsSet) {
  M5UnitByte device{false};
  this->attach_(device);
  device.set_automatic_colors(0x00FF00, 0x1A0000);
  device.setup();
  ASSERT_FALSE(device.is_failed());
  EXPECT_EQ(this->bus_.regs[REG_LED_MODE], LED_MODE_AUTOMATIC);
  for (uint8_t channel = 0; channel < CHANNEL_COUNT; channel++) {
    const uint8_t *bit_0 = &this->bus_.regs[REG_AUTOMATIC_COLOR_0 + channel * 4];
    const uint8_t *bit_1 = &this->bus_.regs[REG_AUTOMATIC_COLOR_1 + channel * 4];
    // Little-endian 0x00RRGGBB
    EXPECT_EQ(bit_1[0], 0x00);
    EXPECT_EQ(bit_1[1], 0xFF);
    EXPECT_EQ(bit_1[2], 0x00);
    EXPECT_EQ(bit_0[2], 0x1A);
    EXPECT_EQ(bit_0[1], 0x00);
  }
  for (uint8_t led = 0; led < LED_COUNT; led++)
    EXPECT_EQ(this->bus_.regs[REG_BRIGHTNESS + led], 255);
}

TEST_F(M5UnitByteTest, ByteButtonShowsOnColorWhileStatusBitIsClear) {
  M5UnitByte device{true};
  this->attach_(device);
  device.set_automatic_colors(0x0000FF, 0x000000);
  device.setup();
  ASSERT_FALSE(device.is_failed());
  EXPECT_EQ(this->bus_.regs[REG_AUTOMATIC_COLOR_0], 0xFF);
  EXPECT_EQ(this->bus_.regs[REG_AUTOMATIC_COLOR_1], 0x00);
}

TEST_F(M5UnitByteTest, HostLedsStartDark) {
  M5UnitByte device{false};
  this->attach_(device);
  this->bus_.regs[REG_LED_MODE] = LED_MODE_AUTOMATIC;
  this->bus_.regs[REG_COLOR] = 0x55;
  device.set_host_leds();
  device.setup();
  ASSERT_FALSE(device.is_failed());
  EXPECT_EQ(this->bus_.regs[REG_LED_MODE], LED_MODE_HOST);
  this->run_loop_(device);
  EXPECT_EQ(this->bus_.writes_to(REG_COLOR), 1u);
  EXPECT_EQ(this->bus_.regs[REG_COLOR], 0x00);
}

TEST_F(M5UnitByteTest, ColorsOfOneLoopGoOutInOneWrite) {
  M5UnitByte device{false};
  this->attach_(device);
  device.setup();
  device.set_led(0, 0x11, 0x22, 0x33);
  device.set_led(5, 0xFF, 0x00, 0x00);
  device.set_led(INDICATOR_LED, 0x00, 0x00, 0xFF);
  this->run_loop_(device);
  ASSERT_EQ(this->bus_.writes_to(REG_COLOR), 1u);
  const ByteBus::Write &write = this->bus_.writes.back();
  ASSERT_EQ(write.data.size(), LED_COUNT * 4u);
  EXPECT_EQ(write.data[0], 0x33);
  EXPECT_EQ(write.data[1], 0x22);
  EXPECT_EQ(write.data[2], 0x11);
  EXPECT_EQ(write.data[3], 0x00);
  EXPECT_EQ(write.data[5 * 4 + 2], 0xFF);
  EXPECT_EQ(write.data[INDICATOR_LED * 4], 0xFF);
  // Nothing changed, so nothing is written
  this->run_loop_(device);
  EXPECT_EQ(this->bus_.writes_to(REG_COLOR), 1u);
}

TEST_F(M5UnitByteTest, LedOutOfRangeIsIgnored) {
  M5UnitByte device{false};
  this->attach_(device);
  device.setup();
  device.set_led(LED_COUNT, 0xFF, 0xFF, 0xFF);
  this->run_loop_(device);
  EXPECT_EQ(this->bus_.writes_to(REG_COLOR), 0u);
}

TEST_F(M5UnitByteTest, FailedColorWriteIsRetried) {
  M5UnitByte device{false};
  this->attach_(device);
  device.setup();
  device.set_led(1, 0x01, 0x02, 0x03);
  this->bus_.absent = true;
  this->run_loop_(device);
  EXPECT_TRUE(device.status_has_warning());
  this->bus_.absent = false;
  this->run_loop_(device);
  EXPECT_FALSE(device.status_has_warning());
  EXPECT_EQ(this->bus_.regs[REG_COLOR + 4], 0x03);
}

}  // namespace esphome::m5_unit_byte::testing
