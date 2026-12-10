#pragma once

#include <array>

#include "esphome/components/i2c/i2c.h"
#include "esphome/core/component.h"
#include "esphome/core/defines.h"
#include "esphome/core/log.h"

#ifdef USE_SENSOR
#include "esphome/components/sensor/sensor.h"
#endif

#include "mlx90640_calibration.h"

namespace esphome::mlx90640 {

/// Colour of a temperature on the thermal palette, from black for the coolest (0) through purple, red and yellow to
/// white for the warmest (1), as 0xRRGGBB. Display lambdas can pass it to Color().
uint32_t thermal_color(float fraction);

/// Refresh rate codes of control register 1; the rate is subpages per second, so a full image takes two.
enum class RefreshRate : uint8_t {
  REFRESH_RATE_0_5HZ = 0,
  REFRESH_RATE_1HZ,
  REFRESH_RATE_2HZ,
  REFRESH_RATE_4HZ,
  REFRESH_RATE_8HZ,
};

enum class ReadState : uint8_t {
  READ_STATE_WAITING = 0,  ///< Waiting for the sensor to finish a subpage.
  READ_STATE_READING,      ///< Reading the subpage from the sensor's RAM, a piece per loop.
  READ_STATE_CALCULATING,  ///< The subpage is read; its temperatures are calculated on the next loop.
};

/// Thermal camera with 32 x 24 pixels on I2C. Reads every subpage the sensor measures, so the image stays current,
/// and publishes the coolest, warmest and average pixel and the sensor's own temperature on each update.
class MLX90640Component : public PollingComponent, public i2c::I2CDevice {
 public:
  void setup() override;
  void loop() override;
  void update() override;
  void dump_config() override;

  void set_refresh_rate(RefreshRate refresh_rate) { this->refresh_rate_ = refresh_rate; }
  void set_emissivity(float emissivity) { this->emissivity_ = emissivity; }
#ifdef USE_SENSOR
  void set_min_temperature_sensor(sensor::Sensor *sensor) { this->min_temperature_sensor_ = sensor; }
  void set_max_temperature_sensor(sensor::Sensor *sensor) { this->max_temperature_sensor_ = sensor; }
  void set_average_temperature_sensor(sensor::Sensor *sensor) { this->average_temperature_sensor_ = sensor; }
  void set_ambient_temperature_sensor(sensor::Sensor *sensor) { this->ambient_temperature_sensor_ = sensor; }
#endif

  /// Temperatures of the latest full image in °C, row by row from the top left.
  const std::array<float, PIXELS> &get_temperatures() const { return this->temperatures_; }
  float get_temperature(uint8_t column, uint8_t row) const { return this->temperatures_[row * COLUMNS + column]; }
  float get_min_temperature() const { return this->min_temperature_; }
  float get_max_temperature() const { return this->max_temperature_; }
  float get_average_temperature() const { return this->average_temperature_; }
  float get_ambient_temperature() const { return this->ambient_temperature_; }
  /// Counts the full images read since boot, so a reader can tell when a new one is ready.
  uint32_t get_image_count() const { return this->image_count_; }

 protected:
  bool read_words_(uint16_t reg, uint16_t *out, size_t words);
  bool write_word_(uint16_t reg, uint16_t value);
  void poll_status_();
  void read_piece_();
  void calculate_();
  void finish_image_();
  void lost_(const LogString *step);

  Calibration calibration_;
  /// One subpage, see FRAME_WORDS. Also holds the EEPROM during setup.
  std::array<uint16_t, FRAME_WORDS> frame_{};
  /// Each subpage updates half of these pixels; a full image is copied to temperatures_.
  std::array<float, PIXELS> working_{};
  std::array<float, PIXELS> temperatures_{};
  RefreshRate refresh_rate_{RefreshRate::REFRESH_RATE_2HZ};
  ReadState state_{ReadState::READ_STATE_WAITING};
  float emissivity_{0.95f};
  float min_temperature_{NAN};
  float max_temperature_{NAN};
  float average_temperature_{NAN};
  float ambient_temperature_{NAN};
  uint32_t image_count_{0};
  uint32_t last_status_poll_{0};
  uint16_t control_{0};
  uint16_t words_read_{0};
  /// Subpages calculated since the last full image, as a bit per subpage.
  uint8_t subpages_seen_{0};
  uint32_t published_image_count_{0};
#ifdef USE_SENSOR
  sensor::Sensor *min_temperature_sensor_{nullptr};
  sensor::Sensor *max_temperature_sensor_{nullptr};
  sensor::Sensor *average_temperature_sensor_{nullptr};
  sensor::Sensor *ambient_temperature_sensor_{nullptr};
#endif
};

}  // namespace esphome::mlx90640
