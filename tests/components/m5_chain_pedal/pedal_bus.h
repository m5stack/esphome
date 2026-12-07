#pragma once

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <initializer_list>
#include <thread>
#include <vector>

#include <gtest/gtest.h>

#include "esphome/components/m5_chain_pedal/m5_chain_pedal.h"
#include "esphome/components/uart/uart_component.h"

namespace esphome::m5_chain_pedal::testing {

class MockUART : public uart::UARTComponent {
 public:
  void inject(const std::vector<uint8_t> &bytes) { this->rx_.insert(this->rx_.end(), bytes.begin(), bytes.end()); }
  size_t available() override { return this->rx_.size() - this->position_; }
  bool read_array(uint8_t *data, size_t size) override {
    if (size > this->available())
      return false;
    std::copy_n(this->rx_.data() + this->position_, size, data);
    this->position_ += size;
    return true;
  }
  bool peek_byte(uint8_t *data) override {
    if (!this->available())
      return false;
    *data = this->rx_[this->position_];
    return true;
  }
  void write_array(const uint8_t *data, size_t size) override { this->written.emplace_back(data, data + size); }
  uart::UARTFlushResult flush() override { return uart::UARTFlushResult::UART_FLUSH_RESULT_ASSUMED_SUCCESS; }
  void check_logger_conflict() override {}
#if defined(USE_ESP8266) || defined(USE_ESP32)
  void load_settings(bool) override {}
#endif

  std::vector<std::vector<uint8_t>> written;

 protected:
  std::vector<uint8_t> rx_;
  size_t position_{0};
};

class TestPedal : public M5ChainPedal {
 public:
  using M5ChainPedal::poll_next_;
};

static constexpr uint8_t INDEX = 1;

inline uint8_t cmd(PedalCommand command) { return static_cast<uint8_t>(command); }
inline uint8_t cmd(m5_chain_base::ChainCommand command) { return static_cast<uint8_t>(command); }

inline std::vector<uint8_t> packet(uint8_t command, std::initializer_list<uint8_t> data = {}) {
  std::array<uint8_t, m5_chain_base::MAX_PACKET_SIZE> buffer{};
  uint16_t size = 0;
  EXPECT_TRUE(m5_chain_base::M5ChainBase::build_packet(INDEX, command, data.begin(), data.size(), buffer.data(),
                                                       buffer.size(), &size));
  return {buffer.begin(), buffer.begin() + size};
}

/// Let the bus gap between two requests pass, then run the loop.
inline void step(M5ChainPedal &pedal) {
  std::this_thread::sleep_for(std::chrono::milliseconds(m5_chain_base::INTER_REQUEST_DELAY_MS + 5));
  pedal.loop();
}

/// Answer the request on the wire and let the next one go out.
inline void answer(MockUART &uart, M5ChainPedal &pedal, uint8_t command, std::initializer_list<uint8_t> data) {
  uart.inject(packet(command, data));
  pedal.loop();
  step(pedal);
}

}  // namespace esphome::m5_chain_pedal::testing
