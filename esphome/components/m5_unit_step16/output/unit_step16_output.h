#pragma once

#include "esphome/components/output/float_output.h"
#include "../unit_step16_sensor.h"

namespace esphome {
namespace m5_unit_step16 {

// Output channel enumeration
enum OutputChannel {
  LED_BRIGHTNESS = 0,
  RGB_BRIGHTNESS = 1,
  RGB_RED = 2,
  RGB_GREEN = 3,
  RGB_BLUE = 4,
};

class UnitStep16Output final : public output::FloatOutput, public Component {
 public:
  void set_parent(UnitStep16Component *parent) { parent_ = parent; }
  void set_channel(OutputChannel channel) { channel_ = channel; }

  void write_state(float state) override;

 protected:
  UnitStep16Component *parent_{nullptr};
  OutputChannel channel_{LED_BRIGHTNESS};
};

}  // namespace m5_unit_step16
}  // namespace esphome
