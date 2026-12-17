#include <gtest/gtest.h>

#include <utility>
#include <vector>

#include "esphome/components/aw9523b/aw9523b.h"

namespace esphome::aw9523b::testing {

namespace {

constexpr uint8_t REG_INPUT_P0 = 0x00;
constexpr uint8_t REG_INPUT_P1 = 0x01;
constexpr uint8_t REG_OUTPUT_P0 = 0x02;
constexpr uint8_t REG_CONFIG_P0 = 0x04;
constexpr uint8_t REG_CONFIG_P1 = 0x05;
constexpr uint8_t REG_INT_P0 = 0x06;
constexpr uint8_t REG_INT_P1 = 0x07;
constexpr uint8_t REG_ID = 0x10;
constexpr uint8_t REG_GCR = 0x11;
constexpr uint8_t REG_LED_MODE_P0 = 0x12;
constexpr uint8_t REG_LED_MODE_P1 = 0x13;
constexpr uint8_t REG_SW_RST = 0x7F;

// Models the AW9523B register file: the command byte selects a register and reads and writes
// auto-increment from there. Only what the component touches is modelled.
class FakeBus : public i2c::I2CBus {
 public:
  static constexpr uint8_t ADDRESS = 0x58;

  i2c::ErrorCode write_readv(uint8_t address, const uint8_t *write_buffer, size_t write_count, uint8_t *read_buffer,
                             size_t read_count) override {
    EXPECT_EQ(address, ADDRESS);
    if (this->fail)
      return i2c::ERROR_TIMEOUT;
    EXPECT_GE(write_count, 1u);
    const uint8_t reg = write_buffer[0];

    if (read_count != 0) {
      this->reads++;
      this->read_registers.push_back(reg);
      for (size_t i = 0; i < read_count; i++)
        read_buffer[i] = this->regs[(reg + i) & 0x7F];
      return i2c::ERROR_OK;
    }

    this->writes++;
    if (write_count == 2 && reg == REG_SW_RST) {
      this->power_on_();
      return i2c::ERROR_OK;
    }
    for (size_t i = 1; i < write_count; i++)
      this->regs[(reg + i - 1) & 0x7F] = write_buffer[i];
    return i2c::ERROR_OK;
  }

  /// Power-on defaults from the datasheet: GPIO mode, outputs low, every interrupt enabled,
  /// and the input ports reflecting the pin levels.
  void power_on_() {
    for (auto &reg : this->regs)
      reg = 0x00;
    this->regs[REG_ID] = 0x23;
    this->regs[REG_LED_MODE_P0] = 0xFF;
    this->regs[REG_LED_MODE_P1] = 0xFF;
  }

  uint8_t regs[128]{};
  /// Register selected by each read transaction, in order.
  std::vector<uint8_t> read_registers;
  unsigned reads{0};
  unsigned writes{0};
  bool fail{false};
};

}  // namespace

class AW9523BTest : public ::testing::Test {
 protected:
  void SetUp() override {
    this->bus_.power_on_();
    this->component_.set_i2c_bus(&this->bus_);
    this->component_.set_i2c_address(FakeBus::ADDRESS);
  }

  FakeBus bus_;
  AW9523BComponent component_;
  // On the host digital_read() returns the inverted flag, so this doubles as the INTN level.
  InternalGPIOPin int_pin_;
};

TEST_F(AW9523BTest, SetupWritesGcrAndMasksEveryInterrupt) {
  this->component_.set_p0_drive_mode(PUSH_PULL);
  this->component_.set_led_max_current(CURRENT_HALF);
  this->component_.setup();

  ASSERT_FALSE(this->component_.is_failed());
  // GCR: D[1:0] is the global Imax, D4 the P0 push-pull flag, everything else stays 0.
  EXPECT_EQ(this->bus_.regs[REG_GCR], 0x12);
  // The chip powers up with every interrupt enabled.
  EXPECT_EQ(this->bus_.regs[REG_INT_P0], 0xFF);
  EXPECT_EQ(this->bus_.regs[REG_INT_P1], 0xFF);
  // A hub without LED outputs must leave every pin in GPIO mode.
  EXPECT_EQ(this->bus_.regs[REG_LED_MODE_P0], 0xFF);
  EXPECT_EQ(this->bus_.regs[REG_LED_MODE_P1], 0xFF);
}

TEST_F(AW9523BTest, SetupFailsWhenTheDeviceIsAbsent) {
  this->bus_.fail = true;
  this->component_.setup();

  EXPECT_TRUE(this->component_.is_failed());
}

TEST_F(AW9523BTest, InputPinEnablesOnlyItsOwnInterrupt) {
  this->int_pin_.set_inverted(true);  // INTN released
  this->component_.set_interrupt_pin(&this->int_pin_);
  this->component_.setup();

  this->component_.pin_mode(3, gpio::FLAG_INPUT);
  EXPECT_EQ(this->bus_.regs[REG_CONFIG_P0], 0x08);
  EXPECT_EQ(this->bus_.regs[REG_INT_P0], 0xF7);
  EXPECT_EQ(this->bus_.regs[REG_INT_P1], 0xFF);

  this->component_.pin_mode(11, gpio::FLAG_INPUT);
  EXPECT_EQ(this->bus_.regs[REG_CONFIG_P1], 0x08);
  EXPECT_EQ(this->bus_.regs[REG_INT_P1], 0xF7);

  // A pin driven as an output must not be watched.
  this->component_.pin_mode(3, gpio::FLAG_OUTPUT);
  EXPECT_EQ(this->bus_.regs[REG_CONFIG_P0], 0x00);
  EXPECT_EQ(this->bus_.regs[REG_INT_P0], 0xFF);
}

TEST_F(AW9523BTest, InputWithoutInterruptPinKeepsInterruptsMasked) {
  this->component_.setup();

  this->component_.pin_mode(3, gpio::FLAG_INPUT);
  EXPECT_EQ(this->bus_.regs[REG_CONFIG_P0], 0x08);
  EXPECT_EQ(this->bus_.regs[REG_INT_P0], 0xFF);
}

TEST_F(AW9523BTest, LedModeLeavesTheOtherPinsInGpioMode) {
  this->component_.setup();

  ASSERT_TRUE(this->component_.setup_led_mode(0));
  EXPECT_EQ(this->bus_.regs[REG_LED_MODE_P0], 0xFE);
  EXPECT_EQ(this->bus_.regs[REG_LED_MODE_P1], 0xFF);

  ASSERT_TRUE(this->component_.setup_led_mode(9));
  EXPECT_EQ(this->bus_.regs[REG_LED_MODE_P0], 0xFE);
  EXPECT_EQ(this->bus_.regs[REG_LED_MODE_P1], 0xFD);
}

TEST_F(AW9523BTest, ReadingEitherPortReadsBothBeforeReturning) {
  this->component_.setup();
  this->bus_.regs[REG_INPUT_P0] = 0x08;  // pin 3 high
  this->bus_.regs[REG_INPUT_P1] = 0x08;  // pin 11 high
  // Without an interrupt pin the loop invalidates the cache once per pass.
  this->component_.loop();
  this->bus_.read_registers.clear();

  // The chip only releases INTN once both input ports have been read, in separate transactions.
  EXPECT_TRUE(this->component_.digital_read(3));
  EXPECT_EQ(this->bus_.read_registers, (std::vector<uint8_t>{REG_INPUT_P0, REG_INPUT_P1}));
  EXPECT_FALSE(this->component_.digital_read(4));

  EXPECT_TRUE(this->component_.digital_read(11));
  EXPECT_FALSE(this->component_.digital_read(12));
  // The second port was part of the same hardware read, so it is served from the cache.
  EXPECT_EQ(this->bus_.read_registers.size(), 2u);
}

TEST_F(AW9523BTest, LoopReadsInputsWhileIntnIsAsserted) {
  this->int_pin_.set_inverted(false);  // INTN asserted
  this->component_.set_interrupt_pin(&this->int_pin_);
  this->component_.setup();
  this->component_.pin_mode(3, gpio::FLAG_INPUT);

  this->bus_.regs[REG_INPUT_P0] = 0x08;
  this->bus_.read_registers.clear();
  this->component_.loop();

  EXPECT_EQ(this->bus_.read_registers, (std::vector<uint8_t>{REG_INPUT_P0, REG_INPUT_P1}));
  // digital_read() is served from the cache the loop refreshed.
  EXPECT_TRUE(this->component_.digital_read(3));
  EXPECT_EQ(this->bus_.read_registers.size(), 2u);
}

TEST_F(AW9523BTest, LedCurrentUsesTheRegisterFromTheDatasheet) {
  this->component_.setup();

  const std::pair<uint8_t, uint8_t> cases[] = {
      {0, 0x24}, {7, 0x2B}, {8, 0x20}, {11, 0x23}, {12, 0x2C}, {15, 0x2F},
  };
  for (const auto &[pin, reg] : cases) {
    this->component_.write_led_current(pin, 0x40 + pin);
    EXPECT_EQ(this->bus_.regs[reg], 0x40 + pin) << "pin " << int(pin);
  }
}

TEST_F(AW9523BTest, OutputPinWritesBothPortsAtOnce) {
  this->component_.setup();

  this->component_.pin_mode(4, gpio::FLAG_OUTPUT);
  this->component_.digital_write(4, true);
  EXPECT_EQ(this->bus_.regs[REG_OUTPUT_P0], 0x10);
  EXPECT_EQ(this->bus_.regs[REG_CONFIG_P0], 0x00);
}

}  // namespace esphome::aw9523b::testing
