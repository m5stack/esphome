#include "ftservo_number.h"

#include <cstdlib>

#include "esphome/core/hal.h"
#include "esphome/core/log.h"

namespace esphome::ftservo {

ESPHOME_LOG_TAG(TAG, "ftservo.number");

void ServoPositionNumber::control(float value) {
  int current_pos;
  if (!this->parent_->read_sensor_value(ServoSensorField::POSITION, current_pos)) {
    ESP_LOGW(TAG, "Failed to read current position");
    return;
  }
  this->publish_state(value);
  int target_pos = static_cast<int>(value);
  int speed = this->parent_->get_servo_speed();
  int time = this->parent_->get_servo_time();

  this->parent_->move(target_pos, time, speed);
  delay(std::abs(target_pos - current_pos) * 1000 / speed + 100);
  this->parent_->write_torque_enable(false);
}

}  // namespace esphome::ftservo
