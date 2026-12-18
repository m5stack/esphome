// These tests pin the AXP192 model table to the datasheet. They check the table
// itself (addresses, bit positions, voltage windows, lookup tables) rather than
// the shared axp_base mechanics, which axp_base's own tests already cover.

#include <gtest/gtest.h>

#include <cmath>
#include <cstdint>
#include <string>

#include "esphome/components/axp192/axp192.h"

#include "axp192_test.h"

namespace esphome::axp192::testing {

TEST_F(Axp192Test, ModelDescribesTheChipAndItsRegisterBlocks) {
  const axp_base::AxpModel &model = this->axp_.get_model();

  EXPECT_STREQ(model.name, "AXP192");
  // The AXP192 has no chip ID register, so setup() can only probe the bus.
  EXPECT_EQ(model.chip_id_reg, axp_base::AXP_REG_NONE);
  EXPECT_EQ(model.status_base, 0x00);
  EXPECT_EQ(model.status_count, 2);
  EXPECT_EQ(model.irq_status_base, 0x44);
  EXPECT_EQ(model.irq_enable_base, 0x40);
  EXPECT_EQ(model.irq_status_count, 4);
  // Coulomb counters, but no state of charge register.
  EXPECT_EQ(model.gauge_soc_reg, axp_base::AXP_REG_NONE);
}

TEST_F(Axp192Test, SetupSucceedsWithoutAChipIdRegister) {
  this->axp_.setup();

  EXPECT_TRUE(this->axp_.is_chip_ready());
  EXPECT_FALSE(this->axp_.is_failed());
}

TEST_F(Axp192Test, SetupFailsWhenTheChipDoesNotAnswer) {
  this->bus_.failure = i2c::ERROR_NOT_ACKNOWLEDGED;

  this->axp_.setup();

  EXPECT_TRUE(this->axp_.is_failed());
}

TEST_F(Axp192Test, EveryRailIsListedWithItsDatasheetRegister) {
  struct Expectation {
    const char *name;
    uint8_t enable_reg;
    uint8_t enable_mask;
    uint8_t vsel_reg;
    uint8_t vsel_mask;
    uint8_t vsel_shift;
  };
  // REG 12H switches every output except LDOIO0, which is GPIO0's third function
  // (REG 90H). Voltage registers are REG 23H, 26H, 27H, 28H and 91H.
  const Expectation expected[] = {
      {"DCDC1", 0x12, 0x01, 0x26, 0x7F, 0},
      {"DCDC2", 0x12, 0x10, 0x23, 0x3F, 0},
      {"DCDC3", 0x12, 0x02, 0x27, 0x7F, 0},
      {"LDO2", 0x12, 0x04, 0x28, 0xF0, 4},
      {"LDO3", 0x12, 0x08, 0x28, 0x0F, 0},
      {"LDOIO0", 0x90, 0x07, 0x91, 0xF0, 4},
      {"EXTEN", 0x12, 0x40, axp_base::AXP_REG_NONE, 0x00, 0},
  };

  ASSERT_EQ(this->axp_.get_model().rail_count, sizeof(expected) / sizeof(expected[0]));
  for (const Expectation &e : expected) {
    const axp_base::AxpRail *r = this->rail(e.name);
    ASSERT_NE(r, nullptr) << e.name;
    EXPECT_EQ(r->enable_reg, e.enable_reg) << e.name;
    EXPECT_EQ(r->enable_mask, e.enable_mask) << e.name;
    EXPECT_EQ(r->enable_mask, e.enable_mask) << e.name;
    EXPECT_EQ(r->enable_value, e.name == "LDOIO0" ? 0x02 : e.enable_mask)
        << e.name << " (enable is set by writing ones, except for LDOIO0's function field)";
    EXPECT_EQ(r->vsel_reg, e.vsel_reg) << e.name;
    EXPECT_EQ(r->vsel_mask, e.vsel_mask) << e.name;
    EXPECT_EQ(r->vsel_shift, e.vsel_shift) << e.name;
  }
}

TEST_F(Axp192Test, ConverterVoltageWindowsFollowTheDatasheet) {
  struct Expectation {
    const char *name;
    uint16_t min_mv;
    uint16_t max_mv;
    uint16_t step_mv;
    uint8_t max_code;
  };
  // REG 23H: 0.7-2.275 V in 25 mV steps (63). REG 26H/27H: 0.7-3.5 V (112).
  // REG 28H/91H: 1.8-3.3 V in 100 mV steps (15).
  const Expectation expected[] = {
      {"DCDC1", 700, 3500, 25, 112}, {"DCDC2", 700, 2275, 25, 63},  {"DCDC3", 700, 3500, 25, 112},
      {"LDO2", 1800, 3300, 100, 15}, {"LDO3", 1800, 3300, 100, 15}, {"LDOIO0", 1800, 3300, 100, 15},
  };

  for (const Expectation &e : expected) {
    const axp_base::AxpRail *r = this->rail(e.name);
    ASSERT_NE(r, nullptr) << e.name;
    ASSERT_EQ(r->range_count, 1) << e.name;

    uint8_t code = 0xFF;
    ASSERT_TRUE(axp_base::AxpComponent::encode_voltage(*r, e.min_mv, code)) << e.name;
    EXPECT_EQ(code, 0) << e.name;
    ASSERT_TRUE(axp_base::AxpComponent::encode_voltage(*r, e.max_mv, code)) << e.name;
    EXPECT_EQ(code, e.max_code) << e.name;
    // One step beyond either end must be refused, not clamped.
    EXPECT_FALSE(axp_base::AxpComponent::encode_voltage(*r, e.max_mv + e.step_mv, code)) << e.name;
    EXPECT_FALSE(axp_base::AxpComponent::encode_voltage(*r, e.min_mv - e.step_mv, code)) << e.name;
    // Values between two steps are not representable either.
    EXPECT_FALSE(axp_base::AxpComponent::encode_voltage(*r, e.min_mv + 1, code)) << e.name;
  }

  // EXTEN switches an external regulator; it has no voltage of its own.
  const axp_base::AxpRail *exten = this->rail("EXTEN");
  ASSERT_NE(exten, nullptr);
  EXPECT_FALSE(axp_base::axp_rail_has_voltage(*exten));
  EXPECT_TRUE(axp_base::axp_rail_has_enable(*exten));
}

TEST_F(Axp192Test, Ldo2AndLdo3ShareRegister28WithoutDisturbingEachOther) {
  const axp_base::AxpRail *ldo2 = this->rail("LDO2");
  const axp_base::AxpRail *ldo3 = this->rail("LDO3");
  ASSERT_NE(ldo2, nullptr);
  ASSERT_NE(ldo3, nullptr);

  ASSERT_TRUE(this->axp_.set_rail_voltage(ldo2, 3000));
  EXPECT_EQ(this->bus_.read(0x28), 0xC0);

  ASSERT_TRUE(this->axp_.set_rail_voltage(ldo3, 1800));
  EXPECT_EQ(this->bus_.read(0x28), 0xC0) << "LDO3 already reads 1.8 V, so nothing must change";

  ASSERT_TRUE(this->axp_.set_rail_voltage(ldo3, 2500));
  EXPECT_EQ(this->bus_.read(0x28), 0xC7) << "LDO2's field must survive";
}

TEST_F(Axp192Test, RailsShareRegister12WithoutTouchingTheirNeighbours) {
  const axp_base::AxpRail *exten = this->rail("EXTEN");
  const axp_base::AxpRail *dcdc2 = this->rail("DCDC2");
  ASSERT_NE(exten, nullptr);
  ASSERT_NE(dcdc2, nullptr);

  this->bus_.poke(0x12, 0x00);

  ASSERT_TRUE(this->axp_.set_rail_enabled(dcdc2, true));
  EXPECT_EQ(this->bus_.read(0x12), 0x10);

  ASSERT_TRUE(this->axp_.set_rail_enabled(exten, true));
  EXPECT_EQ(this->bus_.read(0x12), 0x50);

  ASSERT_TRUE(this->axp_.set_rail_enabled(dcdc2, false));
  EXPECT_EQ(this->bus_.read(0x12), 0x40);
}

TEST_F(Axp192Test, Ldoio0IsTurnedOffByFloatingGpio0) {
  const axp_base::AxpRail *ldoio = this->rail("LDOIO0");
  ASSERT_NE(ldoio, nullptr);

  // REG 90H bits 2:0 select GPIO0's function: 010 is the low noise LDO and 110
  // is float, which is the closest thing to "off" the chip offers.
  this->bus_.poke(0x90, 0x04);  // ADC input, as if something else had set it

  ASSERT_TRUE(this->axp_.set_rail_enabled(ldoio, true));
  EXPECT_EQ(this->bus_.read(0x90), 0x02);
  EXPECT_TRUE(this->axp_.is_rail_enabled(ldoio));

  ASSERT_TRUE(this->axp_.set_rail_enabled(ldoio, false));
  EXPECT_EQ(this->bus_.read(0x90), 0x06) << "off must float the pin, not select code 0 (open drain output)";
  EXPECT_FALSE(this->axp_.is_rail_enabled(ldoio));
}

TEST_F(Axp192Test, AdcChannelsMatchTheDatasheetAddressesAndScaling) {
  struct Expectation {
    const char *name;
    uint8_t enable_reg;
    uint8_t enable_bit;
    uint8_t hi_reg;
    uint8_t lo_reg;
    uint8_t lo_bits;
    float lsb;
  };
  // REG 82H/83H enable the channels; the data registers are the ADC block. The
  // scaling is the datasheet's per channel step, in the unit the entity
  // publishes, so the voltage channels are volts per count.
  const Expectation expected[] = {
      {"battery_voltage", 0x82, 7, 0x78, 0x79, 4, 0.0011f},
      {"battery_charge_current", 0x82, 6, 0x7A, 0x7B, 5, 0.0005f},
      {"battery_discharge_current", 0x82, 6, 0x7C, 0x7D, 5, 0.0005f},
      {"acin_voltage", 0x82, 5, 0x56, 0x57, 4, 0.0017f},
      {"acin_current", 0x82, 4, 0x58, 0x59, 4, 0.000625f},
      {"vbus_voltage", 0x82, 3, 0x5A, 0x5B, 4, 0.0017f},
      {"vbus_current", 0x82, 2, 0x5C, 0x5D, 4, 0.000375f},
      {"aps_voltage", 0x82, 1, 0x7E, 0x7F, 4, 0.0014f},
      {"ts_voltage", 0x82, 0, 0x62, 0x63, 4, 0.0008f},
      {"die_temperature", 0x83, 7, 0x5E, 0x5F, 4, 0.1f},
      {"gpio0_voltage", 0x83, 3, 0x64, 0x65, 4, 0.0005f},
      {"gpio1_voltage", 0x83, 2, 0x66, 0x67, 4, 0.0005f},
      {"gpio2_voltage", 0x83, 1, 0x68, 0x69, 4, 0.0005f},
      {"gpio3_voltage", 0x83, 0, 0x6A, 0x6B, 4, 0.0005f},
  };

  ASSERT_EQ(this->axp_.get_model().adc_count, 15);
  for (const Expectation &e : expected) {
    const axp_base::AxpAdcChannel *c = this->channel(e.name);
    ASSERT_NE(c, nullptr) << e.name;
    EXPECT_EQ(c->enable_reg, e.enable_reg) << e.name;
    EXPECT_EQ(c->enable_bit, e.enable_bit) << e.name;
    EXPECT_EQ(c->hi_reg, e.hi_reg) << e.name;
    EXPECT_EQ(c->hi_mask, 0xFF) << e.name;
    EXPECT_EQ(c->mid_reg, axp_base::AXP_REG_NONE) << e.name;
    EXPECT_EQ(c->lo_reg, e.lo_reg) << e.name;
    EXPECT_EQ(c->lo_bits, e.lo_bits) << e.name;
    EXPECT_EQ(c->lo_shift, 0) << e.name << " (the low bits are right aligned)";
    EXPECT_FLOAT_EQ(c->lsb, e.lsb) << e.name;
  }
}

TEST_F(Axp192Test, BatteryVoltageIsAHigh8Low4Value) {
  // 4000 counts at 1.1 mV per count is 4.4 V.
  this->bus_.poke(0x78, (4000 >> 4) & 0xFF);
  this->bus_.poke(0x79, 4000 & 0x0F);

  const axp_base::AxpAdcChannel *c = this->channel("battery_voltage");
  ASSERT_NE(c, nullptr);
  EXPECT_NEAR(this->axp_.read_adc(*c), 4.4f, 0.0001f);

  // The low register carries only its bottom four bits.
  this->bus_.poke(0x78, 0x00);
  this->bus_.poke(0x79, 0xFA);
  EXPECT_NEAR(this->axp_.read_adc(*c), 0.011f, 0.0001f);
}

TEST_F(Axp192Test, BatteryCurrentIsAHigh8Low5Value) {
  // 1000 counts at 0.5 mA per count is 0.5 A.
  this->bus_.poke(0x7A, (1000 >> 5) & 0xFF);
  this->bus_.poke(0x7B, 1000 & 0x1F);

  const axp_base::AxpAdcChannel *c = this->channel("battery_charge_current");
  ASSERT_NE(c, nullptr);
  EXPECT_NEAR(this->axp_.read_adc(*c), 0.5f, 0.0001f);
}

TEST_F(Axp192Test, BatteryPowerIsATwentyFourBitValue) {
  // Pbat = raw * 1.1 mV * 0.5 mA / 1000, published in watts.
  this->bus_.poke(0x70, 0x00);
  this->bus_.poke(0x71, 0x01);
  this->bus_.poke(0x72, 0x00);

  const axp_base::AxpAdcChannel *c = this->channel("battery_power");
  ASSERT_NE(c, nullptr);
  EXPECT_NEAR(this->axp_.read_adc(*c), 256 * 1.1f * 0.5f / 1000.0f / 1000.0f, 1e-7f);
}

TEST_F(Axp192Test, DieTemperatureUsesTheDatasheetOffset) {
  const axp_base::AxpAdcChannel *c = this->channel("die_temperature");
  ASSERT_NE(c, nullptr);

  // 0 counts is the bottom of the range at -144.7 C; 2500 counts adds 250.0 C.
  this->bus_.poke(0x5E, 0x00);
  this->bus_.poke(0x5F, 0x00);
  EXPECT_NEAR(this->axp_.read_adc(*c), -144.7f, 0.01f);

  this->bus_.poke(0x5E, (2500 >> 4) & 0xFF);
  this->bus_.poke(0x5F, 2500 & 0x0F);
  EXPECT_NEAR(this->axp_.read_adc(*c), 105.3f, 0.01f);
}

TEST_F(Axp192Test, StatusFlagsUseTheDocumentedBits) {
  auto flag = [this](const char *name) {
    const axp_base::AxpStatusFlag *f = this->axp_.find_status_flag(name);
    EXPECT_NE(f, nullptr) << name;
    return f != nullptr ? f->bit : axp_base::AxpStatusBit{};
  };

  // REG 00H: 7 ACIN present, 6 ACIN good, 5 VBUS present, 4 VBUS good,
  // 3 VBUS above VHOLD, 2 current direction, 1 ACIN/VBUS shorted, 0 boot source.
  this->bus_.poke(0x00, 0xFF);
  // REG 01H: 7 over temperature, 6 charging, 5 battery present, 3 active mode,
  // 2 charge current limited, 1 power-on mode B.
  this->bus_.poke(0x01, 0xEE);
  ASSERT_TRUE(this->axp_.update_status());

  EXPECT_TRUE(this->axp_.status_bit(flag("acin_present")));
  EXPECT_TRUE(this->axp_.status_bit(flag("acin_good")));
  EXPECT_TRUE(this->axp_.status_bit(flag("vbus_present")));
  EXPECT_TRUE(this->axp_.status_bit(flag("vbus_good")));
  EXPECT_TRUE(this->axp_.status_bit(flag("vbus_above_vhold")));
  EXPECT_TRUE(this->axp_.status_bit(flag("battery_charging")));
  EXPECT_FALSE(this->axp_.status_bit(flag("battery_discharging")));
  EXPECT_TRUE(this->axp_.status_bit(flag("acin_vbus_shorted")));
  EXPECT_TRUE(this->axp_.status_bit(flag("boot_from_acin_vbus")));
  EXPECT_TRUE(this->axp_.status_bit(flag("battery_present")));
  EXPECT_TRUE(this->axp_.status_bit(flag("battery_active_mode")));
  EXPECT_TRUE(this->axp_.status_bit(flag("charge_current_limited")));
  EXPECT_TRUE(this->axp_.status_bit(flag("power_on_mode_b")));

  // REG 00H bit 2 at zero means the battery is supplying the system.
  this->bus_.poke(0x00, 0x00);
  this->bus_.poke(0x01, 0x00);
  ASSERT_TRUE(this->axp_.update_status());

  EXPECT_FALSE(this->axp_.status_bit(flag("battery_charging")));
  EXPECT_TRUE(this->axp_.status_bit(flag("battery_discharging")));
  EXPECT_FALSE(this->axp_.status_bit(flag("vbus_present")));
  EXPECT_FALSE(this->axp_.status_bit(flag("over_temperature")));
}

TEST_F(Axp192Test, EveryEventPointsAtAValidBit) {
  const axp_base::AxpModel &model = this->axp_.get_model();
  ASSERT_EQ(model.event_count, 29);
  for (uint8_t i = 0; i < model.event_count; i++) {
    const axp_base::AxpEvent &event = model.events[i];
    EXPECT_LT(event.status_index, model.irq_status_count) << event.name;
    EXPECT_LT(event.enable_index, model.irq_status_count) << event.name;
    EXPECT_LT(event.bit, 8) << event.name;
    EXPECT_LT(event.enable_bit, 8) << event.name;
  }
}

TEST_F(Axp192Test, EventBitsMatchTheDatasheetStatusRegisters) {
  struct Expectation {
    const char *name;
    uint8_t status_index;
    uint8_t bit;
  };
  // REG 44H to REG 47H.
  const Expectation expected[] = {
      {"acin_over_voltage", 0, 7},
      {"acin_insert", 0, 6},
      {"acin_remove", 0, 5},
      {"vbus_over_voltage", 0, 4},
      {"vbus_insert", 0, 3},
      {"vbus_remove", 0, 2},
      {"vbus_below_vhold", 0, 1},
      {"battery_insert", 1, 7},
      {"battery_remove", 1, 6},
      {"battery_enter_active_mode", 1, 5},
      {"battery_exit_active_mode", 1, 4},
      {"battery_charge_started", 1, 3},
      {"battery_charge_done", 1, 2},
      {"battery_over_temperature", 1, 1},
      {"battery_under_temperature", 1, 0},
      {"die_over_temperature", 2, 7},
      {"charge_current_below_setting", 2, 6},
      {"dcdc1_under_voltage", 2, 5},
      {"dcdc2_under_voltage", 2, 4},
      {"dcdc3_under_voltage", 2, 3},
      {"power_key_short_press", 2, 1},
      {"power_key_long_press", 2, 0},
      {"n_oe_power_on", 3, 7},
      {"n_oe_power_off", 3, 6},
      {"vbus_valid", 3, 5},
      {"vbus_invalid", 3, 4},
      {"vbus_session_valid", 3, 3},
      {"vbus_session_end", 3, 2},
      {"aps_low_voltage", 3, 0},
  };

  const axp_base::AxpModel &model = this->axp_.get_model();
  ASSERT_EQ(model.event_count, sizeof(expected) / sizeof(expected[0]));
  for (const Expectation &e : expected) {
    bool found = false;
    for (uint8_t i = 0; i < model.event_count; i++) {
      if (std::string(model.events[i].name) != e.name)
        continue;
      found = true;
      EXPECT_EQ(model.events[i].status_index, e.status_index) << e.name;
      EXPECT_EQ(model.events[i].bit, e.bit) << e.name;
      // Enable and status registers are indexed the same way on this chip.
      EXPECT_EQ(model.events[i].enable_index, e.status_index) << e.name;
      EXPECT_EQ(model.events[i].enable_bit, e.bit) << e.name;
    }
    EXPECT_TRUE(found) << e.name;
  }
}

TEST_F(Axp192Test, EventsAreReadAndClearedThroughRegisters44To47) {
  this->bus_.poke(0x44, 0x08);  // VBUS insert
  this->bus_.poke(0x45, 0x04);  // charge done
  this->bus_.poke(0x47, 0x01);  // APS low voltage

  uint64_t mask = 0;
  ASSERT_TRUE(this->axp_.read_and_clear_events(mask));

  // vbus_insert is entry 4, battery_charge_done entry 12, aps_low_voltage 28.
  EXPECT_EQ(mask, (uint64_t{1} << 4) | (uint64_t{1} << 12) | (uint64_t{1} << 28));
  EXPECT_EQ(this->bus_.read(0x44), 0x00);
  EXPECT_EQ(this->bus_.read(0x45), 0x00);
  EXPECT_EQ(this->bus_.read(0x47), 0x00);
}

TEST_F(Axp192Test, EnablingEventsWritesRegisters40To43) {
  // Enable only the power key short press event (entry 20).
  ASSERT_TRUE(this->axp_.set_events_enabled(uint64_t{1} << 20));

  EXPECT_EQ(this->bus_.read(0x40), 0x00);
  EXPECT_EQ(this->bus_.read(0x41), 0x00);
  EXPECT_EQ(this->bus_.read(0x42), 0x02);
  EXPECT_EQ(this->bus_.read(0x43), 0x00);
}

TEST_F(Axp192Test, ChargeCurrentLookupMatchesTheDatasheetTable) {
  struct Pair {
    uint16_t milliamps;
    uint8_t code;
  };
  // REG 33H bits 3:0. Every code is a real current, so a small request snaps up
  // to 100 mA instead of turning the charger off.
  const Pair pairs[] = {{100, 0}, {190, 1}, {280, 2},  {360, 3},   {450, 4},   {550, 5},   {630, 6},   {700, 7},
                        {780, 8}, {880, 9}, {960, 10}, {1000, 11}, {1080, 12}, {1160, 13}, {1240, 14}, {1320, 15}};

  for (const Pair &pair : pairs) {
    uint16_t applied = 0;
    ASSERT_TRUE(this->axp_.set_charge_current(pair.milliamps, &applied)) << pair.milliamps;
    EXPECT_EQ(applied, pair.milliamps);
    EXPECT_EQ(this->bus_.read(0x33) & 0x0F, pair.code) << pair.milliamps;

    uint16_t read_back = 0;
    ASSERT_TRUE(this->axp_.get_charge_current(read_back)) << pair.milliamps;
    EXPECT_EQ(read_back, pair.milliamps);
  }

  // Codes above the last entry do not exist, so an oversized request stops at
  // the top of the table.
  uint16_t applied = 0;
  ASSERT_TRUE(this->axp_.set_charge_current(5000, &applied));
  EXPECT_EQ(applied, 1320);

  // Rounding picks the closest entry.
  ASSERT_TRUE(this->axp_.set_charge_current(200, &applied));
  EXPECT_EQ(applied, 190);
}

TEST_F(Axp192Test, ChargeVoltageAndTerminationShareRegister33) {
  // REG 33H: bit 7 charger enable, bits 6:5 target voltage, bit 4 termination
  // current, bits 3:0 charge current.
  this->bus_.poke(0x33, 0x8F);

  ASSERT_TRUE(this->axp_.set_charge_voltage(4360));
  EXPECT_EQ(this->bus_.read(0x33), 0xEF);

  const axp_base::AxpSelect *termination = this->axp_.find_select("charge_termination_current");
  ASSERT_NE(termination, nullptr);
  ASSERT_TRUE(this->axp_.write_select_index(*termination, 1));  // 15 %
  EXPECT_EQ(this->bus_.read(0x33), 0xFF);

  uint16_t millivolt = 0;
  ASSERT_TRUE(this->axp_.get_charge_voltage(millivolt));
  EXPECT_EQ(millivolt, 4360);
}

TEST_F(Axp192Test, VbusCurrentLimitHasAnOffCode) {
  // REG 30H bits 1:0: 00 no limit, 01 500 mA, 11 100 mA. Code 10 is not defined.
  const axp_base::AxpSelect *limit = this->axp_.find_select("vbus_current_limit");
  ASSERT_NE(limit, nullptr);
  ASSERT_EQ(limit->field.count, 3);

  ASSERT_TRUE(this->axp_.write_select_index(*limit, 0));
  EXPECT_EQ(this->bus_.read(0x30) & 0x03, 0x00);
  ASSERT_TRUE(this->axp_.write_select_index(*limit, 1));
  EXPECT_EQ(this->bus_.read(0x30) & 0x03, 0x01);
  ASSERT_TRUE(this->axp_.write_select_index(*limit, 2));
  EXPECT_EQ(this->bus_.read(0x30) & 0x03, 0x03);
}

TEST_F(Axp192Test, ChargerAndCoulombCounterLiveInDifferentRegisters) {
  // REG 33H bit 7 enables the charger; REG B8H bit 7 runs the coulomb counter.
  this->bus_.poke(0x33, 0x0F);
  this->bus_.poke(0xB8, 0x00);

  ASSERT_TRUE(this->axp_.set_charging_enabled(true));
  EXPECT_EQ(this->bus_.read(0x33), 0x8F);
  EXPECT_EQ(this->bus_.read(0xB8), 0x00) << "the counter must be left alone";

  ASSERT_TRUE(this->axp_.set_gauge_enabled(true));
  EXPECT_EQ(this->bus_.read(0xB8), 0x80);

  EXPECT_TRUE(this->axp_.is_charging_enabled());
  EXPECT_TRUE(this->axp_.is_gauge_enabled());

  ASSERT_TRUE(this->axp_.set_charging_enabled(false));
  EXPECT_EQ(this->bus_.read(0x33), 0x0F);
  EXPECT_FALSE(this->axp_.is_charging_enabled());
}

TEST_F(Axp192Test, PowerOffWritesRegister32) {
  // REG 32H bit 7 shuts the chip's outputs down; the battery monitor, CHGLED and
  // N_OE delay settings in the same register must survive.
  this->bus_.poke(0x32, 0x46);

  ASSERT_TRUE(this->axp_.power_off());
  EXPECT_EQ(this->bus_.read(0x32), 0xC6);
}

TEST_F(Axp192Test, ThereIsNoRestartControl) {
  // The AXP192 has no register that restarts the SoC, so asking for one reports
  // that the chip cannot do it instead of writing a bit that means something
  // else.
  this->bus_.poke(0x32, 0x46);

  EXPECT_FALSE(this->axp_.restart());
  EXPECT_EQ(this->bus_.read(0x32), 0x46);
}

TEST_F(Axp192Test, ResetGaugeClearsTheCoulombCounters) {
  // REG B8H bit 5 clears the counters and clears itself again.
  this->bus_.poke(0xB8, 0x80);

  ASSERT_TRUE(this->axp_.reset_gauge());
  EXPECT_EQ(this->bus_.read(0xB8), 0xA0);
}

TEST_F(Axp192Test, ThereIsNoStateOfChargeRegister) {
  uint8_t percent = 0;
  EXPECT_FALSE(this->axp_.read_state_of_charge(percent));
}

TEST_F(Axp192Test, LinearSettingsUseTheirDocumentedScale) {
  struct Expectation {
    const char *name;
    uint8_t reg;
    uint8_t mask;
    int32_t offset;
    uint16_t step;
    uint8_t min_code;
    uint8_t max_code;
  };
  // REG 31H bits 2:0 are VOFF at 100 mV from 2.6 V; REG 86H/87H are the GPIO1
  // ADC interrupt thresholds at 8 mV per count; REG 8AH is the timer in minutes.
  const Expectation expected[] = {
      {"voff_voltage", 0x31, 0x07, 2600, 100, 0, 7},
      {"gpio1_adc_irq_rise", 0x86, 0xFF, 0, 8, 0, 255},
      {"gpio1_adc_irq_fall", 0x87, 0xFF, 0, 8, 0, 255},
      {"timer_minutes", 0x8A, 0x7F, 0, 1, 0, 127},
  };

  ASSERT_EQ(this->axp_.get_model().number_count, sizeof(expected) / sizeof(expected[0]));
  for (const Expectation &e : expected) {
    const axp_base::AxpNumber *n = this->axp_.find_number(e.name);
    ASSERT_NE(n, nullptr) << e.name;
    EXPECT_EQ(n->field.reg, e.reg) << e.name;
    EXPECT_EQ(n->field.mask, e.mask) << e.name;
    EXPECT_EQ(n->offset, e.offset) << e.name;
    EXPECT_EQ(n->step, e.step) << e.name;
    EXPECT_EQ(n->min_code, e.min_code) << e.name;
    EXPECT_EQ(n->max_code, e.max_code) << e.name;
  }

  const axp_base::AxpNumber *voff = this->axp_.find_number("voff_voltage");
  ASSERT_NE(voff, nullptr);
  ASSERT_TRUE(this->axp_.write_number_code(*voff, 7));
  EXPECT_EQ(this->bus_.read(0x31) & 0x07, 0x07);
  EXPECT_EQ(axp_base::AxpComponent::decode_number(*voff, 7), 3300);
}

TEST_F(Axp192Test, SwitchableSettingsNameTheirRegisters) {
  struct Expectation {
    const char *name;
    uint8_t reg;
    uint8_t mask;
  };
  const Expectation expected[] = {
      {"charging", 0x33, 0x80},
      {"gauge", 0xB8, 0x80},
      {"battery_monitor", 0x32, 0x40},
      {"over_temperature_shutdown", 0x8F, 0x04},
      {"vbus_vhold_enable", 0x30, 0x40},
      {"vbus_ignore_n_vbusen", 0x30, 0x80},
      {"backup_battery_charging", 0x35, 0x80},
      {"charge_external_channel", 0x34, 0x04},
      {"dcdc1_force_pwm", 0x80, 0x08},
      {"dcdc2_force_pwm", 0x80, 0x04},
      {"dcdc3_force_pwm", 0x80, 0x02},
  };

  ASSERT_EQ(this->axp_.get_model().flag_count, sizeof(expected) / sizeof(expected[0]));
  for (const Expectation &e : expected) {
    const axp_base::AxpFlag *f = this->axp_.find_flag(e.name);
    ASSERT_NE(f, nullptr) << e.name;
    EXPECT_EQ(f->field.reg, e.reg) << e.name;
    EXPECT_EQ(f->field.mask, e.mask) << e.name;
    EXPECT_EQ(f->on_code, 1) << e.name;
  }
}

TEST_F(Axp192Test, SelectsAndNumbersPointAtTheirOwnRegisters) {
  struct Expectation {
    const char *name;
    uint8_t reg;
    uint8_t mask;
    uint8_t count;
  };
  const Expectation expected[] = {
      {"charge_current", 0x33, 0x0F, 16},
      {"charge_voltage", 0x33, 0x60, 4},
      {"charge_termination_current", 0x33, 0x10, 2},
      {"vbus_current_limit", 0x30, 0x03, 3},
      {"vbus_vhold", 0x30, 0x38, 8},
      {"precharge_timeout", 0x34, 0xC0, 4},
      {"constant_current_timeout", 0x34, 0x03, 4},
      {"power_key_on_time", 0x36, 0xC0, 4},
      {"power_key_long_press", 0x36, 0x30, 4},
      {"power_key_off_time", 0x36, 0x03, 4},
      {"backup_battery_voltage", 0x35, 0x60, 3},
      {"backup_battery_current", 0x35, 0x03, 4},
      {"vbus_valid_voltage", 0x8B, 0x30, 4},
  };

  ASSERT_EQ(this->axp_.get_model().select_count, sizeof(expected) / sizeof(expected[0]));
  for (const Expectation &e : expected) {
    const axp_base::AxpSelect *s = this->axp_.find_select(e.name);
    ASSERT_NE(s, nullptr) << e.name;
    EXPECT_EQ(s->field.reg, e.reg) << e.name;
    EXPECT_EQ(s->field.mask, e.mask) << e.name;
    EXPECT_EQ(s->field.count, e.count) << e.name;
  }
}

TEST_F(Axp192Test, BatteryLevelUsesTheM5UnifiedVoltageCurve) {
  this->bus_.poke(0x01, 0x20);  // battery present
  ASSERT_TRUE(this->axp_.update_status());

  // 3454 raw counts at 1.1 mV per count is 3.7994 V. The upper part of the
  // vendor curve maps it to 60%.
  this->bus_.poke(0x78, static_cast<uint8_t>(3454 >> 4));
  this->bus_.poke(0x79, static_cast<uint8_t>(3454 & 0x0F));
  uint8_t percent = 0xFF;
  ASSERT_TRUE(this->axp_.read_battery_level(percent));
  EXPECT_EQ(percent, 60u);

  // 3000 raw counts is 3.3 V, in the flatter lower part of the curve.
  this->bus_.poke(0x78, static_cast<uint8_t>(3000 >> 4));
  this->bus_.poke(0x79, static_cast<uint8_t>(3000 & 0x0F));
  ASSERT_TRUE(this->axp_.read_battery_level(percent));
  EXPECT_EQ(percent, 8u);
}

TEST_F(Axp192Test, BatteryLevelAccountsForChargeCurrent) {
  this->bus_.poke(0x01, 0x20);  // battery present
  ASSERT_TRUE(this->axp_.update_status());
  this->bus_.poke(0x78, static_cast<uint8_t>(3454 >> 4));
  this->bus_.poke(0x79, static_cast<uint8_t>(3454 & 0x0F));

  // 16 raw counts is 8 mA; at this value the estimate is not reduced.
  this->bus_.poke(0x7A, static_cast<uint8_t>(16 >> 5));
  this->bus_.poke(0x7B, static_cast<uint8_t>(16 & 0x1F));
  uint8_t percent = 0xFF;
  ASSERT_TRUE(this->axp_.read_battery_level(percent));
  EXPECT_EQ(percent, 60u);

  // One count above the threshold subtracts 16 percentage points.
  this->bus_.poke(0x7A, static_cast<uint8_t>(17 >> 5));
  this->bus_.poke(0x7B, static_cast<uint8_t>(17 & 0x1F));
  ASSERT_TRUE(this->axp_.read_battery_level(percent));
  EXPECT_EQ(percent, 44u);

  // A low battery being charged is clamped at zero instead of going negative.
  this->bus_.poke(0x78, static_cast<uint8_t>(3000 >> 4));
  this->bus_.poke(0x79, static_cast<uint8_t>(3000 & 0x0F));
  ASSERT_TRUE(this->axp_.read_battery_level(percent));
  EXPECT_EQ(percent, 0u);
}

TEST_F(Axp192Test, BatteryLevelIsClampedAndNeedsABattery) {
  // The status cache has been read, but the battery-present bit is clear.
  ASSERT_TRUE(this->axp_.update_status());
  uint8_t percent = 0xFF;
  EXPECT_FALSE(this->axp_.read_battery_level(percent));

  this->bus_.poke(0x01, 0x20);  // battery present
  ASSERT_TRUE(this->axp_.update_status());
  // 4000 raw counts is 4.4 V and maps above 100%.
  this->bus_.poke(0x78, static_cast<uint8_t>(4000 >> 4));
  this->bus_.poke(0x79, static_cast<uint8_t>(4000 & 0x0F));
  this->bus_.poke(0x7A, 0);
  this->bus_.poke(0x7B, 0);
  ASSERT_TRUE(this->axp_.read_battery_level(percent));
  EXPECT_EQ(percent, 100u);

  this->bus_.failure = i2c::ERROR_NOT_ACKNOWLEDGED;
  EXPECT_FALSE(this->axp_.read_battery_level(percent));
}

}  // namespace esphome::axp192::testing
