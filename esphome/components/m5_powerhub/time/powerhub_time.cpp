#include "powerhub_time.h"
#include <bit>
namespace esphome::m5_powerhub {
void PowerHubTime::read_time() {
  uint8_t data[7];
  if (this->parent_->is_failed() || !this->status_comm_check(this->parent_->read_bytes(0xC0, data, 7)))
    return;
  ESPTime rtc{};
  rtc.second = data[0];
  rtc.minute = data[1];
  rtc.hour = data[2];
  rtc.day_of_month = data[3];
  rtc.month = data[4];
  rtc.year = 2000 + data[5];
  rtc.day_of_week = data[6] == 0x80 ? 1 : 1 + std::countr_zero(data[6]);
  if (!std::has_single_bit(data[6]) || data[5] > 99 || rtc.second > 59 || !rtc.is_valid(true, false)) {
    this->status_set_warning(LOG_STR("Invalid RTC date"));
    return;
  }
  rtc.recalc_timestamp_utc(false);
  this->synchronize_epoch_(rtc.timestamp);
  this->status_clear_warning();
}
void PowerHubTime::write_time() {
  auto now = this->utcnow();
  if (this->parent_->is_failed() || !now.is_valid() || now.year > 2099)
    return;
  uint8_t data[] = {now.second,
                    now.minute,
                    now.hour,
                    now.day_of_month,
                    now.month,
                    static_cast<uint8_t>(now.year - 2000),
                    static_cast<uint8_t>(1U << (now.day_of_week - 1))};
  this->status_comm_result(this->parent_->write_bytes(0xC0, data, 7));
}
}  // namespace esphome::m5_powerhub
