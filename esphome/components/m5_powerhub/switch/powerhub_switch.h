#pragma once
#include "../powerhub.h"
#include "esphome/components/switch/switch.h"
namespace esphome::m5_powerhub {
class PowerSwitch : public switch_::Switch, public Component, public Parented<PowerHub> {
 public:
  explicit PowerSwitch(uint8_t reg) : reg_(reg) {}
  float get_setup_priority() const override { return setup_priority::HARDWARE; }
  void setup() override;

 protected:
  void write_state(bool state) override;
  uint8_t reg_;
};
}  // namespace esphome::m5_powerhub
