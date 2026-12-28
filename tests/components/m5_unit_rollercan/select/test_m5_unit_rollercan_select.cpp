#include <gtest/gtest.h>

#include "esphome/components/m5_unit_rollercan/select/m5_unit_rollercan_select.h"
#include "../roller_bus.h"

namespace esphome::m5_unit_rollercan::testing {

class M5UnitRollerCANSelectTest : public ::testing::Test {
 protected:
  void SetUp() override {
    this->hub_.set_i2c_bus(&this->bus_);
    this->hub_.set_i2c_address(0x64);
    this->mode_.traits.set_options({"Speed", "Position", "Current", "Encoder"});
    this->mode_.set_parent(&this->hub_);
    this->hub_.set_mode_select(&this->mode_);
  }

  RollerBus bus_;
  M5UnitRollerCAN hub_;
  M5UnitRollerCANModeSelect mode_;
};

TEST_F(M5UnitRollerCANSelectTest, SelectShowsTheUnitsMode) {
  this->bus_.regs[REG_MODE] = 3;
  this->hub_.setup();
  EXPECT_EQ(this->mode_.current_option(), "Current");
  // The button on the unit changes the mode too
  this->bus_.regs[REG_MODE] = 4;
  this->hub_.update();
  EXPECT_EQ(this->mode_.current_option(), "Encoder");
}

TEST_F(M5UnitRollerCANSelectTest, SelectSetsTheMode) {
  this->bus_.regs[REG_MODE] = 1;
  this->hub_.setup();
  this->mode_.make_call().set_option("Position").perform();
  EXPECT_EQ(this->bus_.regs[REG_MODE], 2);
  EXPECT_EQ(this->mode_.current_option(), "Position");
}

}  // namespace esphome::m5_unit_rollercan::testing
