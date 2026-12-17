#include "m5_unit_byte.h"

#include <cinttypes>

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::m5_unit_byte {

ESPHOME_LOG_TAG(TAG, "m5_unit_byte");

static constexpr uint8_t FULL_BRIGHTNESS = 255;

namespace {

// The unit stores a colour as a little-endian uint32_t 0x00RRGGBB
void store_color(uint8_t *dest, uint32_t rgb) {
  dest[0] = static_cast<uint8_t>(rgb);
  dest[1] = static_cast<uint8_t>(rgb >> 8);
  dest[2] = static_cast<uint8_t>(rgb >> 16);
  dest[3] = 0;
}

}  // namespace

void M5UnitByte::setup() {
  if (this->read_register(REG_FIRMWARE_VERSION, &this->firmware_version_, 1) != i2c::ERROR_OK) {
    this->mark_failed(LOG_STR(ESP_LOG_MSG_COMM_FAIL));
    return;
  }
  if (this->automatic_leds_ || this->host_leds_) {
    std::array<uint8_t, LED_COUNT> brightness;
    brightness.fill(FULL_BRIGHTNESS);
    bool ok = this->write_register(REG_BRIGHTNESS, brightness.data(), brightness.size()) == i2c::ERROR_OK;
    if (ok && this->automatic_leds_) {
      // A ByteButton's status bit is 0 while it is pressed, a ByteSwitch's is 1 while it is on
      const uint32_t color_0 = this->active_low_ ? this->on_color_ : this->off_color_;
      const uint32_t color_1 = this->active_low_ ? this->off_color_ : this->on_color_;
      std::array<uint8_t, CHANNEL_COUNT * 4> colors{};
      for (uint8_t channel = 0; channel < CHANNEL_COUNT; channel++)
        store_color(&colors[channel * 4], color_0);
      ok = this->write_register(REG_AUTOMATIC_COLOR_0, colors.data(), colors.size()) == i2c::ERROR_OK;
      for (uint8_t channel = 0; channel < CHANNEL_COUNT; channel++)
        store_color(&colors[channel * 4], color_1);
      ok = ok && this->write_register(REG_AUTOMATIC_COLOR_1, colors.data(), colors.size()) == i2c::ERROR_OK;
    }
    const uint8_t mode = this->automatic_leds_ ? LED_MODE_AUTOMATIC : LED_MODE_HOST;
    if (!ok || this->write_register(REG_LED_MODE, &mode, 1) != i2c::ERROR_OK) {
      this->mark_failed(LOG_STR("Setting up the LEDs failed"));
      return;
    }
    // Show the lights' colours, all off until a light sets its own
    this->leds_dirty_ = this->host_leds_;
  }
#ifdef USE_BINARY_SENSOR
  for (auto *sensor : this->channel_sensors_)
    this->has_channel_sensor_ |= sensor != nullptr;
#endif
  if (this->has_channel_sensor_) {
    this->poll_status_();
  } else if (!this->leds_dirty_) {
    this->disable_loop();
  }
}

void M5UnitByte::loop() {
  if (this->leds_dirty_)
    this->leds_dirty_ = !this->flush_leds_();
  if (this->has_channel_sensor_) {
    this->poll_status_();
  } else if (!this->leds_dirty_) {
    this->disable_loop();
  }
}

bool M5UnitByte::poll_status_() {
  uint8_t status{0};
  if (!this->status_comm_result(this->read_register(REG_STATUS, &status, 1) == i2c::ERROR_OK))
    return false;
  if (this->has_status_ && status == this->last_status_)
    return true;
  this->has_status_ = true;
  this->last_status_ = status;
#ifdef USE_BINARY_SENSOR
  for (uint8_t channel = 0; channel < CHANNEL_COUNT; channel++) {
    binary_sensor::BinarySensor *sensor = this->channel_sensors_[channel];
    if (sensor != nullptr)
      sensor->publish_state(((status >> channel) & 1) != this->active_low_);
  }
#endif
  return true;
}

void M5UnitByte::set_led(uint8_t led, uint8_t red, uint8_t green, uint8_t blue) {
  if (led >= LED_COUNT || this->is_failed())
    return;
  store_color(&this->colors_[led * 4], encode_uint24(red, green, blue));
  if (!this->leds_dirty_) {
    this->leds_dirty_ = true;
    this->enable_loop();
  }
}

bool M5UnitByte::flush_leds_() {
  // The unit queues a frame in its RAM for each colour write, so all nine colours go in one write
  return this->status_comm_result(this->write_register(REG_COLOR, this->colors_.data(), this->colors_.size()) ==
                                  i2c::ERROR_OK);
}

void M5UnitByte::dump_config() {
  ESP_LOGCONFIG(TAG,
                "M5Stack Unit %s:\n"
                "  Firmware version: %u",
                this->active_low_ ? LOG_STR_LITERAL("ByteButton") : LOG_STR_LITERAL("ByteSwitch"),
                this->firmware_version_);
  LOG_I2C_DEVICE(this);
  if (this->automatic_leds_) {
    ESP_LOGCONFIG(TAG,
                  "  LEDs: follow the channels\n"
                  "    On color: 0x%06" PRIX32 "\n"
                  "    Off color: 0x%06" PRIX32,
                  this->on_color_, this->off_color_);
  } else if (this->host_leds_) {
    ESP_LOGCONFIG(TAG, "  LEDs: set by lights");
  }
#ifdef USE_BINARY_SENSOR
  for (uint8_t channel = 0; channel < CHANNEL_COUNT; channel++) {
    if (this->channel_sensors_[channel] != nullptr) {
      ESP_LOGCONFIG(TAG, "  Channel %u: '%s'", channel, this->channel_sensors_[channel]->get_name().c_str());
    }
  }
#endif
}

}  // namespace esphome::m5_unit_byte
