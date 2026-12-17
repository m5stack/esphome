// Tests for the AXP192 status binary sensors.

#include <gtest/gtest.h>

#include "esphome/components/axp192/binary_sensor/axp192_binary_sensor.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

TEST_F(Axp192Test, EveryBinarySensorKeyIsAStatusFlagOfTheModel) {
  for (const char *name :
       {"acin_present", "acin_good", "vbus_present", "vbus_good", "vbus_above_vhold", "battery_charging",
        "battery_discharging", "battery_present", "acin_vbus_shorted", "boot_from_acin_vbus", "over_temperature",
        "battery_active_mode", "charge_current_limited", "power_on_mode_b"}) {
    EXPECT_NE(this->axp_.find_status_flag(name), nullptr) << name;
  }
}

TEST_F(Axp192Test, BinarySensorPublishesTheFlagItWasGiven) {
  this->bus_.poke(0x01, 0x20);  // battery present

  AXP192StatusBinarySensor sensor;
  sensor.set_parent(&this->axp_);
  sensor.set_flag_name("battery_present");
  sensor.setup();
  ASSERT_FALSE(sensor.is_failed());
  ASSERT_TRUE(this->axp_.update_status());

  sensor.publish_from_chip();
  EXPECT_TRUE(sensor.state);

  this->bus_.poke(0x01, 0x00);
  ASSERT_TRUE(this->axp_.update_status());
  sensor.publish_from_chip();
  EXPECT_FALSE(sensor.state);
}

TEST_F(Axp192Test, BinarySensorFailsOnAnUnknownFlag) {
  AXP192StatusBinarySensor sensor;
  sensor.set_parent(&this->axp_);
  // REG 04H's VBUS session bits are outside the cached block and are not flags.
  sensor.set_flag_name("vbus_session_valid");
  sensor.setup();

  EXPECT_TRUE(sensor.is_failed());
}

TEST_F(Axp192Test, BinarySensorStaysSilentWithoutACachedStatus) {
  AXP192StatusBinarySensor sensor;
  sensor.set_parent(&this->axp_);
  sensor.set_flag_name("vbus_present");
  sensor.setup();
  ASSERT_FALSE(sensor.is_failed());

  // Nothing has been polled yet, so there is no status to report.
  sensor.publish_from_chip();
  EXPECT_FALSE(sensor.has_state());
}

}  // namespace esphome::axp192::testing
