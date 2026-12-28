#include <gtest/gtest.h>

#include "esphome/components/m5_unit_rollercan/m5_unit_rollercan.h"
#include "../roller_bus.h"

namespace esphome::m5_unit_rollercan::testing {

TEST(M5UnitRollerCANSensorTest, ReadbacksAreScaled) {
  RollerBus bus;
  M5UnitRollerCAN hub;
  sensor::Sensor speed, position, current, voltage, temperature, encoder;
  hub.set_i2c_bus(&bus);
  hub.set_i2c_address(0x64);
  hub.set_speed_sensor(&speed);
  hub.set_position_sensor(&position);
  hub.set_current_sensor(&current);
  hub.set_voltage_sensor(&voltage);
  hub.set_temperature_sensor(&temperature);
  hub.set_encoder_sensor(&encoder);
  bus.set_i32(REG_SPEED_READBACK, -240000);
  bus.set_i32(REG_POSITION_READBACK, 36050);
  bus.set_i32(REG_CURRENT_READBACK, 12345);
  bus.set_i32(REG_VOLTAGE, 1203);
  bus.set_i32(REG_TEMPERATURE, 31);
  bus.set_i32(REG_ENCODER, -7);
  hub.setup();
  hub.update();
  EXPECT_FLOAT_EQ(speed.state, -2400.0f);
  EXPECT_FLOAT_EQ(position.state, 360.5f);
  EXPECT_FLOAT_EQ(current.state, 123.45f);
  EXPECT_FLOAT_EQ(voltage.state, 12.03f);
  EXPECT_FLOAT_EQ(temperature.state, 31.0f);
  EXPECT_FLOAT_EQ(encoder.state, -7.0f);
}

}  // namespace esphome::m5_unit_rollercan::testing
