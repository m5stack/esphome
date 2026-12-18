// Tests for the AXP192 sensor entities. Living in this subdirectory also tells
// the unit test harness to compile the `sensor` platform of this component.

#include <gtest/gtest.h>

#include <cmath>

#include "esphome/components/axp192/sensor/axp192_sensor.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

TEST_F(Axp192Test, SensorChannelNamesMatchTheModelTable) {
  // The sensor platform refers to channels by these names. A rename on either
  // side would otherwise fail only at runtime on the device.
  for (const char *name :
       {"battery_voltage", "battery_charge_current", "battery_discharge_current", "battery_power", "acin_voltage",
        "acin_current", "vbus_voltage", "vbus_current", "aps_voltage", "ts_voltage", "die_temperature"}) {
    EXPECT_NE(this->axp_.find_adc_channel(name), nullptr) << name;
  }
}

TEST_F(Axp192Test, BatteryVoltageSensorPublishesVolts) {
  // 4000 counts at 1.1 mV per count is 4.4 V.
  this->bus_.poke(0x78, (4000 >> 4) & 0xFF);
  this->bus_.poke(0x79, 4000 & 0x0F);

  AXP192AdcSensor sensor;
  sensor.set_parent(&this->axp_);
  sensor.set_channel_name("battery_voltage");
  sensor.setup();
  ASSERT_FALSE(sensor.is_failed());

  sensor.publish_from_chip();

  EXPECT_NEAR(sensor.state, 4.4f, 0.001f);
}

TEST_F(Axp192Test, AdcSensorSwitchesItsChannelOn) {
  // REG 82H bit 3 is the VBUS voltage channel, which the chip leaves off until
  // asked. The battery and TS channels are on at power-on and stay untouched.
  AXP192AdcSensor sensor;
  sensor.set_parent(&this->axp_);
  sensor.set_channel_name("vbus_voltage");
  sensor.setup();
  ASSERT_FALSE(sensor.is_failed());

  EXPECT_EQ(this->bus_.read(0x82) & 0x08, 0x08);
  EXPECT_EQ(this->bus_.read(0x83) & 0x0F, 0x00);
}

TEST_F(Axp192Test, AdcSensorFailsOnAnUnknownChannel) {
  AXP192AdcSensor sensor;
  sensor.set_parent(&this->axp_);
  sensor.set_channel_name("battery_level");  // the AXP192 has no such channel
  sensor.setup();

  EXPECT_TRUE(sensor.is_failed());

  // A failed sensor must not publish anything.
  this->bus_.poke(0x78, 0x0F);
  sensor.publish_from_chip();
  EXPECT_FALSE(sensor.has_state());
}

TEST_F(Axp192Test, SensorsStaySilentWhenTheBusFails) {
  this->bus_.failure = i2c::ERROR_NOT_ACKNOWLEDGED;

  AXP192AdcSensor sensor;
  sensor.set_parent(&this->axp_);
  sensor.set_channel_name("battery_voltage");
  sensor.setup();
  sensor.publish_from_chip();
  EXPECT_FALSE(sensor.has_state());
}

TEST_F(Axp192Test, HubPollRefreshesStatusAndSensorsTogether) {
  this->bus_.poke(0x00, 0x30);  // VBUS present + good, battery discharging
  this->bus_.poke(0x78, (3545 >> 4) & 0xFF);
  this->bus_.poke(0x79, 3545 & 0x0F);

  AXP192AdcSensor voltage;
  voltage.set_parent(&this->axp_);
  voltage.set_channel_name("battery_voltage");
  voltage.setup();
  this->axp_.add_polled_entity(&voltage);

  this->axp_.update();

  EXPECT_NEAR(voltage.state, 3.8995f, 0.001f);

  const axp_base::AxpStatusFlag *present = this->axp_.find_status_flag("vbus_present");
  ASSERT_NE(present, nullptr);
  EXPECT_TRUE(this->axp_.status_bit(present->bit));
}

TEST_F(Axp192Test, BatteryLevelSensorPublishesTheEstimate) {
  this->bus_.poke(0x01, 0x20);  // battery present
  ASSERT_TRUE(this->axp_.update_status());
  this->bus_.poke(0x78, static_cast<uint8_t>(3454 >> 4));
  this->bus_.poke(0x79, static_cast<uint8_t>(3454 & 0x0F));

  AXP192BatteryLevelSensor sensor;
  sensor.set_parent(&this->axp_);
  sensor.publish_from_chip();

  ASSERT_TRUE(sensor.has_state());
  EXPECT_NEAR(sensor.state, 60.0f, 0.001f);
}

TEST_F(Axp192Test, BatteryLevelSensorStaysSilentWithoutABattery) {
  ASSERT_TRUE(this->axp_.update_status());

  AXP192BatteryLevelSensor sensor;
  sensor.set_parent(&this->axp_);
  sensor.publish_from_chip();

  EXPECT_FALSE(sensor.has_state());
}

}  // namespace esphome::axp192::testing
