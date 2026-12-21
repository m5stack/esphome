#pragma once
#include <cmath>
#include <cstdint>
#include <algorithm>

namespace esphome::m5_powerhub {

// Approximate 2S Li-ion profile. The STM32 reports pack voltage, not cell SOC.
class BatteryEstimator {
 public:
  float sample(int mv, int ma, uint32_t now, uint16_t capacity_mah, uint16_t resistance_mohm) {
    if (mv < 5500 || mv > 8600 || ma < -8000 || ma > 8000) {
      this->level_ = NAN;
      return NAN;
    }
    // M5Unified uses integer millivolts per cell and truncates the percentage.
    if (capacity_mah == 0 && resistance_mohm == 0)
      return std::clamp((mv / 2 - 3300) * 100 / 800, 0, 100);
    const float ocv = mv + std::clamp(ma * resistance_mohm / 1000.0f, -400.0f, 400.0f);
    const float target = percentage(ocv);
    const uint32_t elapsed = now - this->last_ms_;
    // Never integrate across sleep, lost samples or an apparent pack replacement.
    if (!std::isfinite(this->level_) || elapsed > 30000 || std::abs(ocv - this->previous_mv_) > 800) {
      this->level_ = target;
    } else {
      // Positive current discharges the pack. Zero capacity selects voltage-only estimation.
      if (capacity_mah != 0)
        this->level_ -= (ma + this->previous_ma_) * 0.5f * elapsed / (36000.0f * capacity_mah);
      const float tau = capacity_mah == 0 ? 10000.0f : (std::abs(ma) < 100 ? 60000.0f : 600000.0f);
      this->level_ += (target - this->level_) * elapsed / (tau + elapsed);
      this->level_ = std::clamp(this->level_, 0.0f, 100.0f);
    }
    this->last_ms_ = now;
    this->previous_mv_ = ocv;
    this->previous_ma_ = ma;
    return std::round(this->level_);
  }

  static float percentage(float mv) {
    static constexpr uint16_t VOLTAGES[] = {6000, 6800, 7100, 7340, 7440, 7520, 7600, 7700, 7840, 8000, 8200, 8400};
    static constexpr uint8_t LEVELS[] = {0, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100};
    if (mv <= VOLTAGES[0])
      return 0;
    for (unsigned i = 1; i < sizeof(LEVELS); i++) {
      if (mv <= VOLTAGES[i])
        return LEVELS[i - 1] + (mv - VOLTAGES[i - 1]) * (LEVELS[i] - LEVELS[i - 1]) / (VOLTAGES[i] - VOLTAGES[i - 1]);
    }
    return 100;
  }

 protected:
  float level_{NAN};
  float previous_mv_{};
  uint32_t last_ms_{};
  int16_t previous_ma_{};
};
}  // namespace esphome::m5_powerhub
