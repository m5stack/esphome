#pragma once

#include <algorithm>
#include <array>
#include <cstring>
#include <vector>
#include "esphome/components/i2c/i2c_bus.h"

namespace esphome::m5_unit_roller485::testing {

// The unit's STM32 target: the first byte of a write selects a register and the rest write from there, and a read
// returns bytes from the selected register on.
class RollerBus final : public i2c::I2CBus {
 public:
  std::array<uint8_t, 0x100> regs{};
  bool absent{false};
  int fail_read{-1};
  int fail_write{-1};
  int ignore_pid{-1};
  int corrupt_read{-1};
  struct Write {
    uint8_t reg;
    size_t size;
  };
  std::vector<Write> writes;

  i2c::ErrorCode write_readv(uint8_t /*address*/, const uint8_t *out, size_t out_len, uint8_t *in,
                             size_t in_len) override {
    if (this->absent)
      return i2c::ERROR_NOT_ACKNOWLEDGED;
    if (out_len != 0) {
      this->selected_ = out[0];
      if (out_len > 1) {
        this->writes.push_back({out[0], out_len - 1});
        if (out[0] == this->fail_write)
          return i2c::ERROR_NOT_ACKNOWLEDGED;
        if (!(this->ignore_pid >= 0 && out[0] >= this->ignore_pid && out[0] < this->ignore_pid + 12))
          std::copy(out + 1, out + out_len, this->regs.begin() + out[0]);
      }
    }
    if (in_len != 0 && this->selected_ == this->fail_read)
      return i2c::ERROR_NOT_ACKNOWLEDGED;
    std::copy_n(this->regs.begin() + this->selected_, in_len, in);
    if (in_len == 12 && this->selected_ == this->corrupt_read && !this->writes.empty())
      in[8] ^= 1;
    return i2c::ERROR_OK;
  }

  void set_i32(uint8_t reg, int32_t value) { std::memcpy(&this->regs[reg], &value, sizeof(value)); }
  int32_t get_i32(uint8_t reg) const {
    int32_t value;
    std::memcpy(&value, &this->regs[reg], sizeof(value));
    return value;
  }

 protected:
  uint8_t selected_{0};
};

}  // namespace esphome::m5_unit_roller485::testing
