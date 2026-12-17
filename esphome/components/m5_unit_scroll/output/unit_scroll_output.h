#pragma once

#include "esphome/components/output/float_output.h"
#include "../unit_scroll_sensor.h"

namespace esphome {
namespace m5_unit_scroll {

// Output channel enumeration
enum OutputChannel {
  RGB_RED = 0,
  RGB_GREEN = 1,
  RGB_BLUE = 2,
};

class UnitScrollOutput final : public output::FloatOutput, public Component {
 public:
  void set_parent(UnitScrollComponent *parent) { parent_ = parent; }
  void set_channel(OutputChannel channel) { channel_ = channel; }

  void write_state(float state) override;

 protected:
  UnitScrollComponent *parent_{nullptr};
  OutputChannel channel_{RGB_RED};
};

}  // namespace m5_unit_scroll
}  // namespace esphome
