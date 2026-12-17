#pragma once

#include "esphome/components/time/real_time_clock.h"
#include "../powerhub.h"

namespace esphome {
namespace m5_powerhub {

class PowerHubTime : public time::RealTimeClock, public Parented<PowerHub> {
 public:
  void update() override { this->read_time(); }
  void write_time();
  void read_time();
};

}  // namespace m5_powerhub
}  // namespace esphome
