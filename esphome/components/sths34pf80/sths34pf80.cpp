#include "sths34pf80.h"

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::sths34pf80 {

ESPHOME_LOG_TAG(TAG, "sths34pf80");

static constexpr uint8_t REG_WHO_AM_I = 0x0F;
static constexpr uint8_t REG_AVG_TRIM = 0x10;
static constexpr uint8_t REG_PAGE_RW = 0x11;
static constexpr uint8_t REG_CTRL1 = 0x20;
static constexpr uint8_t REG_CTRL2 = 0x21;
static constexpr uint8_t REG_STATUS = 0x23;
static constexpr uint8_t REG_FUNC_STATUS = 0x25;
static constexpr uint8_t REG_TOBJECT_L = 0x26;
static constexpr uint8_t REG_TPRESENCE_L = 0x3A;
static constexpr uint8_t REG_TMOTION_L = 0x3C;

static constexpr uint8_t EMB_PRESENCE_THRESHOLD = 0x20;
static constexpr uint8_t EMB_MOTION_THRESHOLD = 0x22;
static constexpr uint8_t EMB_MOTION_HYSTERESIS = 0x26;
static constexpr uint8_t EMB_PRESENCE_HYSTERESIS = 0x27;
static constexpr uint8_t EMB_RESET_ALGORITHM = 0x2A;

static constexpr uint8_t CTRL2_BOOT = 0x80;
static constexpr uint8_t CTRL2_FUNCTION_CFG = 0x10;
static constexpr uint8_t PAGE_RW_WRITE = 0x40;
static constexpr uint8_t PAGE_RW_READ = 0x20;
static constexpr uint8_t FUNC_CFG_ADDRESS = 0x08;
static constexpr uint8_t FUNC_CFG_DATA = 0x09;

bool STHS34PF80Component::read_bytes_(uint8_t reg, uint8_t *data, uint8_t len) {
  return this->read_register(reg, data, len) == i2c::ERROR_OK;
}

bool STHS34PF80Component::write_byte_(uint8_t reg, uint8_t value) {
  return this->write_register(reg, &value, 1) == i2c::ERROR_OK;
}

bool STHS34PF80Component::func_cfg_write_(uint8_t embedded_addr, const uint8_t *data, uint8_t len) {
  if (!this->write_byte_(REG_CTRL2, CTRL2_FUNCTION_CFG))
    return false;
  if (!this->write_byte_(REG_PAGE_RW, PAGE_RW_WRITE))
    return false;
  if (!this->write_byte_(FUNC_CFG_ADDRESS, embedded_addr))
    return false;
  for (uint8_t i = 0; i < len; i++) {
    if (!this->write_byte_(FUNC_CFG_DATA, data[i]))
      return false;
  }
  if (!this->write_byte_(REG_PAGE_RW, 0x00))
    return false;
  return this->write_byte_(REG_CTRL2, 0x00);
}

bool STHS34PF80Component::read_threshold_(uint8_t embedded_addr, uint16_t *value) {
  if (!this->write_byte_(REG_CTRL2, CTRL2_FUNCTION_CFG))
    return false;
  if (!this->write_byte_(REG_PAGE_RW, PAGE_RW_READ))
    return false;

  uint8_t low;
  uint8_t high;
  bool ok = this->write_byte_(FUNC_CFG_ADDRESS, embedded_addr) && this->read_bytes_(FUNC_CFG_DATA, &low, 1) &&
            this->write_byte_(FUNC_CFG_ADDRESS, embedded_addr + 1) && this->read_bytes_(FUNC_CFG_DATA, &high, 1);

  ok = this->write_byte_(REG_PAGE_RW, 0x00) && ok;
  ok = this->write_byte_(REG_CTRL2, 0x00) && ok;
  if (ok)
    *value = encode_uint16(high, low);
  return ok;
}

bool STHS34PF80Component::algo_reset_() {
  const uint8_t reset = 1;
  return this->func_cfg_write_(EMB_RESET_ALGORITHM, &reset, 1);
}

void STHS34PF80Component::setup() {
  if (!this->check_chip_id(this, REG_WHO_AM_I, 0xD3))
    return;

  if (!this->setup_check(this->write_byte_(REG_CTRL2, CTRL2_BOOT)))
    return;
  // The OTP reload needs at least 2.5 ms. Use 10 ms for margin before writing the configuration bank.
  delay(10);

  if (!this->setup_check(this->write_byte_(REG_AVG_TRIM, 0x02)))
    return;
  if (!this->setup_check(this->write_byte_(REG_CTRL1, 0x10)))
    return;

  const uint8_t presence_threshold[2] = {static_cast<uint8_t>(this->presence_threshold_),
                                         static_cast<uint8_t>(this->presence_threshold_ >> 8)};
  if (!this->setup_check(this->func_cfg_write_(EMB_PRESENCE_THRESHOLD, presence_threshold, sizeof(presence_threshold)),
                         LOG_STR("Failed to set presence threshold")))
    return;

  const uint8_t motion_threshold[2] = {static_cast<uint8_t>(this->motion_threshold_),
                                       static_cast<uint8_t>(this->motion_threshold_ >> 8)};
  if (!this->setup_check(this->func_cfg_write_(EMB_MOTION_THRESHOLD, motion_threshold, sizeof(motion_threshold)),
                         LOG_STR("Failed to set motion threshold")))
    return;

  if (!this->setup_check(this->func_cfg_write_(EMB_MOTION_HYSTERESIS, &this->motion_hysteresis_, 1),
                         LOG_STR("Failed to set motion hysteresis")))
    return;
  if (!this->setup_check(this->func_cfg_write_(EMB_PRESENCE_HYSTERESIS, &this->presence_hysteresis_, 1),
                         LOG_STR("Failed to set presence hysteresis")))
    return;

  uint16_t threshold_readback;
  if (!this->setup_check(this->read_threshold_(EMB_PRESENCE_THRESHOLD, &threshold_readback),
                         LOG_STR("Failed to read presence threshold")))
    return;
  if (threshold_readback != this->presence_threshold_) {
    ESP_LOGE(TAG, "Presence threshold readback was %u, expected %u", threshold_readback, this->presence_threshold_);
    this->mark_failed(LOG_STR("Presence threshold verification failed"));
    return;
  }

  if (!this->setup_check(this->algo_reset_(), LOG_STR("Failed to reset presence algorithm")))
    return;

  const uint8_t ctrl1 = static_cast<uint8_t>(0x10 | (this->odr_ & 0x0F));
  this->setup_check(this->write_byte_(REG_CTRL1, ctrl1), LOG_STR("Failed to start sensor"));
}

void STHS34PF80Component::dump_config() {
  ESP_LOGCONFIG(TAG, "STHS34PF80:");
  LOG_I2C_DEVICE(this);
  if (this->is_failed())
    return;
  ESP_LOGCONFIG(TAG, "  ODR register value: %u", this->odr_);
  ESP_LOGCONFIG(TAG, "  Presence threshold: %u", this->presence_threshold_);
  ESP_LOGCONFIG(TAG, "  Motion threshold: %u", this->motion_threshold_);
  ESP_LOGCONFIG(TAG, "  Presence hysteresis: %u", this->presence_hysteresis_);
  ESP_LOGCONFIG(TAG, "  Motion hysteresis: %u", this->motion_hysteresis_);
  LOG_SENSOR("  ", "Presence", this->presence_sensor_);
  LOG_SENSOR("  ", "Motion", this->motion_sensor_);
  LOG_SENSOR("  ", "Object Temperature", this->temperature_sensor_);
  LOG_BINARY_SENSOR("  ", "Presence Flag", this->pres_flag_sensor_);
  LOG_BINARY_SENSOR("  ", "Motion Flag", this->mot_flag_sensor_);
  LOG_UPDATE_INTERVAL(this);
}

void STHS34PF80Component::update() {
  uint8_t status;
  if (!this->read_bytes_(REG_STATUS, &status, 1)) {
    ESP_LOGW(TAG, "Reading STATUS failed");
    this->status_comm_result(false, LOG_STR("Reading STATUS failed"));
    return;
  }
  if ((status & 0x04) == 0) {
    this->status_comm_result(true);
    return;
  }

  bool ok = true;
  uint8_t func_status;
  if (this->read_bytes_(REG_FUNC_STATUS, &func_status, 1)) {
    if (this->pres_flag_sensor_ != nullptr)
      this->pres_flag_sensor_->publish_state((func_status & 0x04) != 0);
    if (this->mot_flag_sensor_ != nullptr)
      this->mot_flag_sensor_->publish_state((func_status & 0x02) != 0);
  } else {
    ESP_LOGW(TAG, "Reading FUNC_STATUS failed");
    ok = false;
  }

  uint8_t data[2];
  if (this->temperature_sensor_ != nullptr) {
    if (this->read_bytes_(REG_TOBJECT_L, data, sizeof(data))) {
      const auto raw = static_cast<int16_t>(encode_uint16(data[1], data[0]));
      this->temperature_sensor_->publish_state(raw / 2000.0f);
    } else {
      ESP_LOGW(TAG, "Reading object temperature failed");
      ok = false;
    }
  }

  if (this->presence_sensor_ != nullptr) {
    if (this->read_bytes_(REG_TPRESENCE_L, data, sizeof(data))) {
      this->presence_sensor_->publish_state(static_cast<int16_t>(encode_uint16(data[1], data[0])));
    } else {
      ESP_LOGW(TAG, "Reading presence value failed");
      ok = false;
    }
  }

  if (this->motion_sensor_ != nullptr) {
    if (this->read_bytes_(REG_TMOTION_L, data, sizeof(data))) {
      this->motion_sensor_->publish_state(static_cast<int16_t>(encode_uint16(data[1], data[0])));
    } else {
      ESP_LOGW(TAG, "Reading motion value failed");
      ok = false;
    }
  }

  this->status_comm_result(ok);
}

}  // namespace esphome::sths34pf80
