#pragma once
#include "../powerhub.h"
namespace esphome::m5_powerhub {
class RS485CANOutputVoltageNumber : public number::Number, public Parented<PowerHub> {
 protected:
  void control(float value) override { this->parent_->configure_output(true, value); }
};
class RS485CANOutputCurrentNumber : public number::Number, public Parented<PowerHub> {
 protected:
  void control(float value) override { this->parent_->configure_output(false, value); }
};
}  // namespace esphome::m5_powerhub
