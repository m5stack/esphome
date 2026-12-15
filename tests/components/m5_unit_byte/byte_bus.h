#pragma once

#include <algorithm>
#include <array>
#include <vector>
#include "esphome/components/i2c/i2c_bus.h"

namespace esphome::m5_unit_byte::testing {

// The unit's STM32 firmware: a register byte with data writes from that register on, and a register byte joined
// to a read by a repeated START reads from it.
class ByteBus final : public i2c::I2CBus {
 public:
  struct Write {
    uint8_t reg;
    std::vector<uint8_t> data;
  };

  std::array<uint8_t, 0x100> regs{};
  std::vector<Write> writes;
  bool absent{false};

  i2c::ErrorCode write_readv(uint8_t /*address*/, const uint8_t *out, size_t out_len, uint8_t *in,
                             size_t in_len) override {
    if (this->absent)
      return i2c::ERROR_NOT_ACKNOWLEDGED;
    if (out_len == 0)
      return i2c::ERROR_INVALID_ARGUMENT;
    if (out_len > 1) {
      std::copy(out + 1, out + out_len, this->regs.begin() + out[0]);
      this->writes.push_back({out[0], std::vector<uint8_t>(out + 1, out + out_len)});
    }
    std::copy_n(this->regs.begin() + out[0], in_len, in);
    return i2c::ERROR_OK;
  }

  size_t writes_to(uint8_t reg) const {
    return std::count_if(this->writes.begin(), this->writes.end(), [reg](const Write &w) { return w.reg == reg; });
  }
};

}  // namespace esphome::m5_unit_byte::testing
