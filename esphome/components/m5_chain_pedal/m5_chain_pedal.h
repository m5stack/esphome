#pragma once

#include <cstdint>

#include "esphome/components/m5_chain_base/m5_chain_base.h"
#include "esphome/core/defines.h"
#ifdef USE_BINARY_SENSOR
#include "esphome/components/binary_sensor/binary_sensor.h"
#endif
#ifdef USE_EVENT
#include "esphome/components/event/event.h"
#endif
#ifdef USE_SELECT
#include "esphome/components/select/select.h"
#endif

namespace esphome::m5_chain_pedal {

enum class PedalCommand : uint8_t {
  PEDAL_COMMAND_EVENT_REPORT = 0xE0,
  PEDAL_COMMAND_GET_BUTTON_STATE = 0xE1,
  PEDAL_COMMAND_GET_SWITCH_STATE = 0xE2,
  PEDAL_COMMAND_SET_WORK_MODE = 0xE3,
  PEDAL_COMMAND_GET_WORK_MODE = 0xE4,
  PEDAL_COMMAND_SET_EVENT_MODE = 0xE5,
};

/// Number of RGB LEDs on the pedal.
static constexpr uint8_t PEDAL_LED_COUNT = 4;

/// Work waiting for the bus. Lower values are sent first: settings, then readings, then light frames, so a
/// running light effect cannot hold the readings back.
enum class PedalJob : uint8_t {
  PEDAL_JOB_EVENT_MODE = 0,
  PEDAL_JOB_SET_WORK_MODE,
  PEDAL_JOB_READ_WORK_MODE,
  PEDAL_JOB_READ_SWITCH,
  PEDAL_JOB_READ_BUTTON,
  PEDAL_JOB_BRIGHTNESS,
  PEDAL_JOB_LEDS,
  PEDAL_JOB_COUNT,
};

/// Hub for one M5Stack Chain Pedal: a foot switch with four RGB LEDs on the Chain bus.
class M5ChainPedal : public m5_chain_base::M5ChainBase {
#ifdef USE_BINARY_SENSOR
  SUB_BINARY_SENSOR(pressed)
  SUB_BINARY_SENSOR(switch_state)
#endif
#ifdef USE_SELECT
  SUB_SELECT(work_mode)
#endif

 public:
  void setup() override;
  void dump_config() override;

#ifdef USE_EVENT
  void set_click_event(event::Event *click_event) { this->click_event_ = click_event; }
#endif

  /// 0 = single click, 1 = switch. Not saved to the pedal's flash.
  void set_work_mode(uint8_t mode);
  /// Show these colours, R, G, B per LED. The pedal's brightness is pinned to full the first time.
  void set_leds(const uint8_t *rgb);

 protected:
  void on_response(const m5_chain_base::ChainFrame &frame) override;
  void on_unsolicited(const m5_chain_base::ChainFrame &frame) override;
  void on_request_timeout(uint8_t index, uint8_t command) override;
  void poll_next_() override;

  void queue_job_(PedalJob job) { this->pending_jobs_ |= 1u << static_cast<uint8_t>(job); }
  void send_next_job_();
  /// Queue a read of the physical pedal; with only_when_due, only once the update interval has passed.
  void queue_button_read_(bool only_when_due);
  /// Handle a reading, wherever it came from. False when the frame is not a reading.
  bool handle_reading_(const m5_chain_base::ChainFrame &frame);
  void handle_event_(const m5_chain_base::ChainFrame &frame);
  void publish_switch_state_(bool on);
  void publish_work_mode_(uint8_t mode);
  void mark_alive_();

#ifdef USE_EVENT
  event::Event *click_event_{nullptr};
#endif
  uint8_t leds_[PEDAL_LED_COUNT * 3]{};
  uint8_t work_mode_{0};
  uint16_t pending_jobs_{0};
#ifdef USE_BINARY_SENSOR
  uint32_t last_button_read_{0};
#endif
  /// The job whose request is on the wire, PEDAL_JOB_COUNT when none.
  PedalJob active_job_{PedalJob::PEDAL_JOB_COUNT};
  bool brightness_set_{false};
  bool timeout_warning_active_{false};
};

}  // namespace esphome::m5_chain_pedal
