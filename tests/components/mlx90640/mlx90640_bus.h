#pragma once

#include <algorithm>
#include <array>
#include <cstdint>

#include "esphome/components/i2c/i2c_bus.h"
#include "esphome/components/mlx90640/mlx90640_calibration.h"

namespace esphome::mlx90640::testing {

/// An MLX90640 on the bus: 16-bit big-endian registers, the EEPROM at 0x2400, the subpage RAM at 0x0400, the
/// status register at 0x8000 and control register 1 at 0x800D.
class MLX90640Bus final : public i2c::I2CBus {
 public:
  std::array<uint16_t, EEPROM_WORDS> eeprom{};
  std::array<uint16_t, RAM_WORDS> ram{};
  uint16_t status{0};
  uint16_t control{0x0901};
  bool absent{false};
  /// After this many RAM reads the sensor finishes overwrite_with, as if the read were too slow; 0 for never.
  int overwrite_after_ram_reads{0};
  const uint16_t *overwrite_with{nullptr};
  int ram_reads{0};

  /// Puts a subpage into RAM and flags it as new, as the sensor does when it finishes one.
  void finish_subpage(const uint16_t *frame) {
    std::copy_n(frame, RAM_WORDS, this->ram.begin());
    this->status = (this->status & ~0x0009) | 0x0008 | (frame[FRAME_SUBPAGE] & 0x0001);
  }

  i2c::ErrorCode write_readv(uint8_t /*address*/, const uint8_t *out, size_t out_len, uint8_t *in,
                             size_t in_len) override {
    if (this->absent || out_len < 2)
      return i2c::ERROR_NOT_ACKNOWLEDGED;
    const uint16_t reg = (out[0] << 8) | out[1];
    for (size_t i = 2; i + 1 < out_len; i += 2)
      this->write_word_(reg + (i - 2) / 2, (out[i] << 8) | out[i + 1]);
    for (size_t i = 0; i + 1 < in_len; i += 2) {
      const uint16_t value = this->read_word_(reg + i / 2);
      in[i] = value >> 8;
      in[i + 1] = value;
    }
    if (in_len != 0 && reg >= 0x0400 && reg < 0x0400 + RAM_WORDS &&
        ++this->ram_reads == this->overwrite_after_ram_reads)
      this->finish_subpage(this->overwrite_with);
    return i2c::ERROR_OK;
  }

 protected:
  uint16_t read_word_(uint16_t reg) const {
    if (reg >= 0x2400 && reg < 0x2400 + EEPROM_WORDS)
      return this->eeprom[reg - 0x2400];
    if (reg >= 0x0400 && reg < 0x0400 + RAM_WORDS)
      return this->ram[reg - 0x0400];
    if (reg == 0x8000)
      return this->status;
    if (reg == 0x800D)
      return this->control;
    return 0;
  }

  void write_word_(uint16_t reg, uint16_t value) {
    if (reg == 0x8000) {
      // The subpage number is read only.
      this->status = (this->status & 0x0001) | (value & ~0x0001);
    } else if (reg == 0x800D) {
      this->control = value;
    }
  }
};

}  // namespace esphome::mlx90640::testing
