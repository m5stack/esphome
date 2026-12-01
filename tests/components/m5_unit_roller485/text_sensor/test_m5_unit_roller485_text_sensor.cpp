#include <gtest/gtest.h>

#include "esphome/components/m5_unit_roller485/m5_unit_roller485.h"
#include "../roller_bus.h"

namespace esphome::m5_unit_roller485::testing {

class M5UnitRoller485StatusTest : public ::testing::Test {
 protected:
  void SetUp() override {
    this->hub_.set_i2c_bus(&this->bus_);
    this->hub_.set_i2c_address(0x64);
    this->hub_.set_status_text_sensor(&this->status_);
  }

  std::string status_after_(uint8_t system_status, uint8_t error_code) {
    this->bus_.regs[REG_SYSTEM_STATUS] = system_status;
    this->bus_.regs[REG_ERROR_CODE] = error_code;
    this->hub_.update();
    return this->status_.state;
  }

  RollerBus bus_;
  M5UnitRoller485 hub_;
  text_sensor::TextSensor status_;
};

TEST_F(M5UnitRoller485StatusTest, StatusNamesTheError) {
  this->hub_.setup();
  EXPECT_EQ(this->status_.state, "Standby");
  EXPECT_EQ(this->status_after_(1, 0), "Running");
  EXPECT_EQ(this->status_after_(2, 1), "Over voltage");
  EXPECT_EQ(this->status_after_(2, 2), "Stalled");
  EXPECT_EQ(this->status_after_(2, 0), "Error");
  EXPECT_EQ(this->status_after_(0, 0), "Standby");
}

}  // namespace esphome::m5_unit_roller485::testing
