// Tests for the AXP192 GPIO expander: the function fields in REG 90H-97H and
// the pin wrapper the ESPHome pin platform builds.

#include <gtest/gtest.h>

#include <cstdint>

#include "esphome/components/axp192/axp192.h"

#include "axp192_test.h"

namespace esphome::axp192::testing {

namespace {

constexpr uint8_t GPIO0_FUNCTION_REG = 0x90;
constexpr uint8_t GPIO1_FUNCTION_REG = 0x92;
constexpr uint8_t GPIO2_FUNCTION_REG = 0x93;
constexpr uint8_t GPIO012_LEVEL_REG = 0x94;
constexpr uint8_t GPIO34_FUNCTION_REG = 0x95;
constexpr uint8_t GPIO34_LEVEL_REG = 0x96;
constexpr uint8_t GPIO012_PULLDOWN_REG = 0x97;

}  // namespace

TEST_F(Axp192Test, PinModeSelectsInputOrOpenDrainOutput) {
  // REG 90H/92H/93H bits 2:0: 000 open drain output, 001 plain input.
  const uint8_t regs[] = {GPIO0_FUNCTION_REG, GPIO1_FUNCTION_REG, GPIO2_FUNCTION_REG};

  for (uint8_t pin = 0; pin < 3; pin++) {
    this->bus_.poke(regs[pin], 0x07);  // float, the power-on value

    this->axp_.pin_mode(pin, gpio::FLAG_INPUT);
    EXPECT_EQ(this->bus_.read(regs[pin]), 0x01) << "GPIO" << static_cast<int>(pin);

    this->axp_.pin_mode(pin, gpio::FLAG_OUTPUT);
    EXPECT_EQ(this->bus_.read(regs[pin]), 0x00) << "GPIO" << static_cast<int>(pin);
  }
}

TEST_F(Axp192Test, PinModeSwitchesThePulldownOfTheFirstThreePins) {
  this->axp_.pin_mode(1, gpio::FLAG_INPUT | gpio::FLAG_PULLDOWN);
  EXPECT_EQ(this->bus_.read(GPIO012_PULLDOWN_REG), 0x02);
  EXPECT_EQ(this->bus_.read(GPIO1_FUNCTION_REG), 0x01);

  this->axp_.pin_mode(1, gpio::FLAG_INPUT);
  EXPECT_EQ(this->bus_.read(GPIO012_PULLDOWN_REG), 0x00) << "the other pins keep their setting";
}

TEST_F(Axp192Test, Gpio3AndGpio4NeedTheGpioModeBit) {
  // REG 95H: bit 7 hands the pins to the GPIO block, bits 3:2 are GPIO4 and
  // bits 1:0 are GPIO3, with 01 an open drain output and 10 an input.
  this->bus_.poke(GPIO34_FUNCTION_REG, 0x00);

  this->axp_.pin_mode(3, gpio::FLAG_INPUT);
  EXPECT_EQ(this->bus_.read(GPIO34_FUNCTION_REG), 0x82);

  this->axp_.pin_mode(4, gpio::FLAG_OUTPUT);
  EXPECT_EQ(this->bus_.read(GPIO34_FUNCTION_REG), 0x86) << "GPIO3's field must survive";

  this->axp_.pin_mode(3, gpio::FLAG_OUTPUT);
  EXPECT_EQ(this->bus_.read(GPIO34_FUNCTION_REG), 0x85);
}

TEST_F(Axp192Test, DigitalWritePullsThePinDownOrReleasesIt) {
  // The outputs are open drain, so a one releases the pin to its external
  // pull-up and a zero pulls it down.
  this->bus_.poke(GPIO012_LEVEL_REG, 0x00);
  this->bus_.poke(GPIO34_LEVEL_REG, 0x00);

  this->axp_.digital_write(0, true);
  EXPECT_EQ(this->bus_.read(GPIO012_LEVEL_REG), 0x01);

  this->axp_.digital_write(2, true);
  EXPECT_EQ(this->bus_.read(GPIO012_LEVEL_REG), 0x05);

  this->axp_.digital_write(0, false);
  EXPECT_EQ(this->bus_.read(GPIO012_LEVEL_REG), 0x04) << "GPIO2 must stay released";

  this->axp_.digital_write(4, true);
  EXPECT_EQ(this->bus_.read(GPIO34_LEVEL_REG), 0x02);
  this->axp_.digital_write(3, true);
  EXPECT_EQ(this->bus_.read(GPIO34_LEVEL_REG), 0x03);
  this->axp_.digital_write(3, false);
  EXPECT_EQ(this->bus_.read(GPIO34_LEVEL_REG), 0x02);
}

TEST_F(Axp192Test, DigitalReadTakesTheInputStateBits) {
  // REG 94H bits 6:4 and REG 96H bits 5:4 report the pin levels; the output
  // bits below them must not be mistaken for them.
  this->bus_.poke(GPIO012_LEVEL_REG, 0x07);
  this->bus_.poke(GPIO34_LEVEL_REG, 0x03);

  EXPECT_FALSE(this->axp_.digital_read(0));
  EXPECT_FALSE(this->axp_.digital_read(1));
  EXPECT_FALSE(this->axp_.digital_read(2));
  EXPECT_FALSE(this->axp_.digital_read(3));
  EXPECT_FALSE(this->axp_.digital_read(4));

  this->bus_.poke(GPIO012_LEVEL_REG, 0x60);  // GPIO1 and GPIO2 high
  this->bus_.poke(GPIO34_LEVEL_REG, 0x20);   // GPIO4 high

  EXPECT_FALSE(this->axp_.digital_read(0));
  EXPECT_TRUE(this->axp_.digital_read(1));
  EXPECT_TRUE(this->axp_.digital_read(2));
  EXPECT_FALSE(this->axp_.digital_read(3));
  EXPECT_TRUE(this->axp_.digital_read(4));
}

TEST_F(Axp192Test, PinFiveIsNotAFreeGpio) {
  // GPIO5 shares the N_RSTO pin, which resets the application processor, so it
  // is deliberately not offered. Using it must not reach the bus at all.
  this->axp_.pin_mode(5, gpio::FLAG_OUTPUT);
  EXPECT_EQ(this->bus_.writes, 0u);

  EXPECT_FALSE(this->axp_.digital_read(5));
  this->axp_.digital_write(5, true);
  EXPECT_EQ(this->bus_.writes, 0u);
}

TEST_F(Axp192Test, DigitalIoReportsNothingWhenTheBusFails) {
  this->bus_.failure = i2c::ERROR_TIMEOUT;

  EXPECT_FALSE(this->axp_.digital_read(1));

  this->bus_.failure = i2c::ERROR_OK;
  this->axp_.digital_read(1);
  EXPECT_FALSE(this->axp_.is_failed()) << "a bus error is a warning, not a setup failure";
}

TEST_F(Axp192Test, ExpanderPinForwardsToTheHub) {
  AXP192GPIOPin pin;
  pin.set_parent(&this->axp_);
  pin.set_pin(1);
  pin.set_flags(gpio::FLAG_OUTPUT);
  pin.setup();
  EXPECT_EQ(this->bus_.read(GPIO1_FUNCTION_REG), 0x00);

  pin.digital_write(true);
  EXPECT_EQ(this->bus_.read(GPIO012_LEVEL_REG), 0x02);
  pin.digital_write(false);
  EXPECT_EQ(this->bus_.read(GPIO012_LEVEL_REG), 0x00);

  this->bus_.poke(GPIO012_LEVEL_REG, 0x20);  // GPIO1 reads high
  EXPECT_TRUE(pin.digital_read());
}

TEST_F(Axp192Test, ExpanderPinInvertsBothDirections) {
  AXP192GPIOPin pin;
  pin.set_parent(&this->axp_);
  pin.set_pin(2);
  pin.set_flags(gpio::FLAG_OUTPUT);
  pin.set_inverted(true);
  pin.setup();

  // An inverted pin writes the opposite level to the chip.
  pin.digital_write(false);
  EXPECT_EQ(this->bus_.read(GPIO012_LEVEL_REG), 0x04);

  this->bus_.poke(GPIO012_LEVEL_REG, 0x40);  // reads high
  EXPECT_FALSE(pin.digital_read());
}

TEST_F(Axp192Test, SelectingAOutputOnGpio0TakesTheLdoOver) {
  // LDOIO0 and GPIO0 are the same pin, so an output here replaces the rail.
  this->bus_.poke(GPIO0_FUNCTION_REG, 0x02);  // LDO

  this->axp_.pin_mode(0, gpio::FLAG_OUTPUT);
  EXPECT_EQ(this->bus_.read(GPIO0_FUNCTION_REG), 0x00);

  const axp_base::AxpRail *ldoio = this->rail("LDOIO0");
  ASSERT_NE(ldoio, nullptr);
  EXPECT_FALSE(this->axp_.is_rail_enabled(ldoio));
}

}  // namespace esphome::axp192::testing
