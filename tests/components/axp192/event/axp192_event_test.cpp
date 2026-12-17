// Tests for the AXP192 event entity. Living in this subdirectory also tells the
// unit test harness to compile the `event` platform of this component.

#include <gtest/gtest.h>

#include "esphome/components/axp192/event/axp192_event.h"

#include "../axp192_test.h"

namespace esphome::axp192::testing {

namespace {

// Subscribing from a test is the same call codegen makes: one static table.
const char *const POWER_KEY_EVENTS[] = {"power_key_short_press", "power_key_long_press"};
const char *const VBUS_ONLY_EVENTS[] = {"vbus_insert"};

// Status register bits, from the interrupt table in axp192.cpp.
constexpr uint8_t IRQ_STATUS_1 = 0x44;
constexpr uint8_t VBUS_INSERT_BIT = 0x08;
constexpr uint8_t POWER_KEY_SHORT_BIT = 0x02;

}  // namespace

TEST_F(Axp192Test, EventEntityReportsTheSourceThatFired) {
  AXP192Event entity;
  entity.set_parent(&this->axp_);
  entity.set_event_types_static(POWER_KEY_EVENTS, 2);
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  // Any read of the status registers happens on the hub's loop, so drive it.
  this->bus_.poke(IRQ_STATUS_1 + 2, POWER_KEY_SHORT_BIT);
  LoopBlockingGuard guard(nullptr, nullptr, 1000);
  this->axp_.loop();

  EXPECT_TRUE(entity.has_event());
  EXPECT_EQ(entity.get_last_event_type(), "power_key_short_press");
}

TEST_F(Axp192Test, EventEntityEnablesOnlyTheSourcesItListensFor) {
  AXP192Event entity;
  entity.set_parent(&this->axp_);
  entity.set_event_types_static(VBUS_ONLY_EVENTS, 1);
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  // vbus_insert is bit 3 of the first enable register.
  EXPECT_EQ(this->bus_.read(0x40), 0x08);
  EXPECT_EQ(this->bus_.read(0x41), 0x00);
  EXPECT_EQ(this->bus_.read(0x42), 0x00);
  EXPECT_EQ(this->bus_.read(0x43), 0x00);
}

TEST_F(Axp192Test, TwoEntitiesShareTheChipsInterrupts) {
  AXP192Event keys;
  keys.set_parent(&this->axp_);
  keys.set_event_types_static(POWER_KEY_EVENTS, 2);
  keys.setup();
  ASSERT_FALSE(keys.is_failed());

  AXP192Event vbus;
  vbus.set_parent(&this->axp_);
  vbus.set_event_types_static(VBUS_ONLY_EVENTS, 1);
  vbus.setup();
  ASSERT_FALSE(vbus.is_failed());

  // Both subscriptions stay enabled, so neither entity switched the other off.
  EXPECT_EQ(this->bus_.read(0x40), VBUS_INSERT_BIT);
  EXPECT_EQ(this->bus_.read(0x42), POWER_KEY_SHORT_BIT | 0x01);
}

TEST_F(Axp192Test, EventEntityIgnoresBitsItDidNotSubscribeTo) {
  AXP192Event entity;
  entity.set_parent(&this->axp_);
  entity.set_event_types_static(VBUS_ONLY_EVENTS, 1);
  entity.setup();
  ASSERT_FALSE(entity.is_failed());

  // A power key press is not one of this entity's sources.
  this->bus_.poke(IRQ_STATUS_1 + 2, POWER_KEY_SHORT_BIT);
  LoopBlockingGuard guard(nullptr, nullptr, 1000);
  this->axp_.loop();

  EXPECT_FALSE(entity.has_event());
}

TEST_F(Axp192Test, EventFailsOnAnUnknownSource) {
  AXP192Event entity;
  entity.set_parent(&this->axp_);
  const char *const unknown[] = {"soc_warning_level"};  // an AXP2101 source
  entity.set_event_types_static(unknown, 1);
  entity.setup();

  EXPECT_TRUE(entity.is_failed());
}

}  // namespace esphome::axp192::testing
