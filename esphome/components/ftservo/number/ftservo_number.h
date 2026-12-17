#pragma once

#include "esphome/components/number/number.h"
#include "../ftservo.h"

namespace esphome::ftservo {

class ServoPositionNumber final : public number::Number, public Parented<FTServo> {
 public:
  void control(float value) override;
};

class ServoAngleNumber final : public number::Number, public Parented<FTServo> {
 public:
  void set_use_raw_angle(bool use_raw_angle) { this->use_raw_angle_ = use_raw_angle; }
  void set_angle_offset(float offset) { this->angle_offset_ = offset; }
  void control(float value) override {
    if (use_raw_angle_) {
      this->parent_->move_angle(static_cast<int>(value));
    } else {
      this->parent_->move_angle(static_cast<int>(value + this->angle_offset_));
    }
    this->publish_state(value);
  }

 protected:
  float angle_offset_{0.0f};
  bool use_raw_angle_{true};
};

class ServoSpeedNumber final : public number::Number, public Parented<FTServo> {
 public:
  void control(float value) override {
    this->parent_->set_servo_speed(static_cast<int>(value));
    this->publish_state(value);
  }
};

class ServoTimeNumber final : public number::Number, public Parented<FTServo> {
 public:
  void control(float value) override {
    this->parent_->set_servo_time(static_cast<int>(value));
    this->publish_state(value);
  }
};

}  // namespace esphome::ftservo
