#include "m5_chain_pedal.h"

#include <cstring>

#include "esphome/core/application.h"
#include "esphome/core/log.h"

namespace esphome::m5_chain_pedal {

ESPHOME_LOG_TAG(TAG, "m5_chain_pedal");

using m5_chain_base::ChainCommand;
using m5_chain_base::ChainFrame;
using m5_chain_base::ChainStatus;

static constexpr uint8_t cmd(PedalCommand command) { return static_cast<uint8_t>(command); }
static constexpr uint8_t cmd(ChainCommand command) { return static_cast<uint8_t>(command); }

static constexpr uint8_t OPERATION_SUCCESS = 1;
static constexpr uint8_t WORK_MODE_SWITCH = 1;
/// Second byte of an event report: 0x00 for a click in single click mode, 0x04 for a switch change.
static constexpr uint8_t EVENT_TYPE_SWITCH = 0x04;
static constexpr uint8_t FULL_BRIGHTNESS = 100;

void M5ChainPedal::setup() {
#if defined(USE_EVENT) || defined(USE_BINARY_SENSOR)
  // Reports are on after power up, but another controller may have turned them off.
  bool wants_events = false;
#ifdef USE_EVENT
  wants_events |= this->click_event_ != nullptr;
#endif
#ifdef USE_BINARY_SENSOR
  wants_events |= this->switch_state_binary_sensor_ != nullptr;
  if (this->switch_state_binary_sensor_ != nullptr)
    this->queue_job_(PedalJob::PEDAL_JOB_READ_SWITCH);
#endif
  if (wants_events)
    this->queue_job_(PedalJob::PEDAL_JOB_EVENT_MODE);
#endif
#ifdef USE_SELECT
  if (this->work_mode_select_ != nullptr)
    this->queue_job_(PedalJob::PEDAL_JOB_READ_WORK_MODE);
#endif
  this->send_next_job_();
}

void M5ChainPedal::dump_config() {
  this->dump_base_config();
  ESP_LOGCONFIG(TAG,
                "M5Stack Chain Pedal:\n"
                "  Chain index: %u",
                this->get_chain_index());
#ifdef USE_BINARY_SENSOR
  LOG_BINARY_SENSOR("  ", "Pressed", this->pressed_binary_sensor_);
  LOG_BINARY_SENSOR("  ", "Switch state", this->switch_state_binary_sensor_);
#endif
#ifdef USE_SELECT
  LOG_SELECT("  ", "Work mode", this->work_mode_select_);
#endif
}

void M5ChainPedal::set_work_mode(uint8_t mode) {
  this->work_mode_ = mode;
  this->queue_job_(PedalJob::PEDAL_JOB_SET_WORK_MODE);
  this->send_next_job_();
}

void M5ChainPedal::set_leds(const uint8_t *rgb) {
  std::memcpy(this->leds_, rgb, sizeof(this->leds_));
  // The pedal multiplies every colour by its own brightness, saved in its flash (40 % from the factory).
  if (!this->brightness_set_)
    this->queue_job_(PedalJob::PEDAL_JOB_BRIGHTNESS);
  this->queue_job_(PedalJob::PEDAL_JOB_LEDS);
  this->send_next_job_();
}

void M5ChainPedal::poll_next_() {
  this->queue_button_read_(false);
  this->send_next_job_();
}

void M5ChainPedal::queue_button_read_(bool only_when_due) {
#ifdef USE_BINARY_SENSOR
  if (this->pressed_binary_sensor_ == nullptr || !this->is_update_interval_enabled())
    return;
  const uint32_t now = App.get_loop_component_start_time();
  if (only_when_due && now - this->last_button_read_ < this->get_update_interval())
    return;
  this->last_button_read_ = now;
  this->queue_job_(PedalJob::PEDAL_JOB_READ_BUTTON);
#endif
}

void M5ChainPedal::send_next_job_() {
  if (this->pending_jobs_ == 0 || this->request_pending())
    return;
  // A running light effect keeps a request in flight, and the base only polls an idle device.
  this->queue_button_read_(true);

  PedalJob job = PedalJob::PEDAL_JOB_COUNT;
  for (uint8_t i = 0; i < static_cast<uint8_t>(PedalJob::PEDAL_JOB_COUNT); i++) {
    if (this->pending_jobs_ & (1u << i)) {
      job = static_cast<PedalJob>(i);
      break;
    }
  }

  uint8_t data[2 + sizeof(this->leds_)];
  uint16_t size = 0;
  uint8_t command = 0;
  switch (job) {
    case PedalJob::PEDAL_JOB_EVENT_MODE:
      command = cmd(PedalCommand::PEDAL_COMMAND_SET_EVENT_MODE);
      data[0] = 1;
      size = 1;
      break;
    case PedalJob::PEDAL_JOB_SET_WORK_MODE:
      command = cmd(PedalCommand::PEDAL_COMMAND_SET_WORK_MODE);
      data[0] = this->work_mode_;
      data[1] = 0;  // do not save to flash
      size = 2;
      break;
    case PedalJob::PEDAL_JOB_READ_WORK_MODE:
      command = cmd(PedalCommand::PEDAL_COMMAND_GET_WORK_MODE);
      break;
    case PedalJob::PEDAL_JOB_READ_SWITCH:
      command = cmd(PedalCommand::PEDAL_COMMAND_GET_SWITCH_STATE);
      break;
    case PedalJob::PEDAL_JOB_BRIGHTNESS:
      command = cmd(ChainCommand::CHAIN_COMMAND_SET_RGB_LIGHT);
      data[0] = FULL_BRIGHTNESS;
      data[1] = 0;  // do not save to flash
      size = 2;
      break;
    case PedalJob::PEDAL_JOB_LEDS:
      command = cmd(ChainCommand::CHAIN_COMMAND_SET_RGB_VALUE);
      data[0] = 0;  // first LED
      data[1] = PEDAL_LED_COUNT;
      std::memcpy(data + 2, this->leds_, sizeof(this->leds_));
      size = sizeof(data);
      break;
    case PedalJob::PEDAL_JOB_READ_BUTTON:
      command = cmd(PedalCommand::PEDAL_COMMAND_GET_BUTTON_STATE);
      break;
    case PedalJob::PEDAL_JOB_COUNT:
      return;
  }

  const auto status = this->request(this->get_chain_index(), command, data, size);
  if (status == ChainStatus::CHAIN_STATUS_BUSY)
    return;
  // Clear the job when it leaves, not when it is answered: a new value queued while this one is on the
  // wire must be sent again afterwards.
  this->pending_jobs_ &= ~(1u << static_cast<uint8_t>(job));
  if (status == ChainStatus::CHAIN_STATUS_OK) {
    this->active_job_ = job;
  } else {
    ESP_LOGW(TAG, "Could not queue command 0x%02X (status=%u)", command, static_cast<uint8_t>(status));
    this->status_set_warning();
  }
}

void M5ChainPedal::on_response(const ChainFrame &frame) {
  const PedalJob job = this->active_job_;
  this->active_job_ = PedalJob::PEDAL_JOB_COUNT;
  if (!this->handle_reading_(frame)) {
    // Every other request is a setting: its answer is one operation status byte.
    if (frame.data_size < 1 || frame.data[0] != OPERATION_SUCCESS) {
      ESP_LOGW(TAG, "Chain Pedal rejected command 0x%02X", frame.command);
      this->status_set_warning();
    } else {
      if (job == PedalJob::PEDAL_JOB_BRIGHTNESS) {
        this->brightness_set_ = true;
      } else if (job == PedalJob::PEDAL_JOB_SET_WORK_MODE) {
        this->publish_work_mode_(this->work_mode_);
      }
      this->mark_alive_();
    }
  }
  this->send_next_job_();
}

void M5ChainPedal::on_unsolicited(const ChainFrame &frame) {
  if (frame.index != this->get_chain_index())
    return;
  if (frame.command == cmd(PedalCommand::PEDAL_COMMAND_EVENT_REPORT)) {
    this->handle_event_(frame);
    return;
  }
  // A reading can arrive after its request timed out when it crosses several chain nodes.
  this->handle_reading_(frame);
}

bool M5ChainPedal::handle_reading_(const ChainFrame &frame) {
  const auto command = static_cast<PedalCommand>(frame.command);
  if (command != PedalCommand::PEDAL_COMMAND_GET_BUTTON_STATE &&
      command != PedalCommand::PEDAL_COMMAND_GET_SWITCH_STATE && command != PedalCommand::PEDAL_COMMAND_GET_WORK_MODE)
    return false;
  if (frame.data_size < 1) {
    this->status_set_warning();
    return true;
  }
  const uint8_t value = frame.data[0];
  switch (command) {
    case PedalCommand::PEDAL_COMMAND_GET_BUTTON_STATE:
#ifdef USE_BINARY_SENSOR
      if (this->pressed_binary_sensor_ != nullptr)
        this->pressed_binary_sensor_->publish_state(value != 0);
#endif
      break;
    case PedalCommand::PEDAL_COMMAND_GET_SWITCH_STATE:
      this->publish_switch_state_(value != 0);
      break;
    default:
      this->work_mode_ = value;
      this->publish_work_mode_(value);
      break;
  }
  this->mark_alive_();
  return true;
}

void M5ChainPedal::handle_event_(const ChainFrame &frame) {
  if (frame.data_size < 2) {
    ESP_LOGW(TAG, "Malformed Chain Pedal event report");
    return;
  }
  // The pedal sends a 16-bit code, low byte first: 0x0000 is a click in single click mode, 0x0401 and
  // 0x0400 the switch turning on and off in switch mode.
  const uint8_t status = frame.data[0];
  const uint8_t type = frame.data[1];
  ESP_LOGD(TAG, "Chain Pedal event 0x%02X%02X", type, status);
  if (type == EVENT_TYPE_SWITCH) {
    this->publish_switch_state_(status != 0);
  } else if (type != 0 || status != 0) {
    ESP_LOGW(TAG, "Unknown Chain Pedal event 0x%02X%02X", type, status);
    return;
  }
  // Either way the pedal was clicked.
#ifdef USE_EVENT
  if (this->click_event_ != nullptr)
    this->click_event_->trigger("click");
#endif
  this->mark_alive_();
}

void M5ChainPedal::publish_switch_state_(bool on) {
#ifdef USE_BINARY_SENSOR
  if (this->switch_state_binary_sensor_ != nullptr)
    this->switch_state_binary_sensor_->publish_state(on);
#endif
}

void M5ChainPedal::publish_work_mode_(uint8_t mode) {
#ifdef USE_SELECT
  if (this->work_mode_select_ != nullptr && mode <= WORK_MODE_SWITCH)
    this->work_mode_select_->publish_state(mode);
#endif
}

void M5ChainPedal::mark_alive_() {
  if (this->timeout_warning_active_) {
    // The pedal may have restarted while it was away: it then forgets the switch state, the work mode set
    // here and the LED brightness.
    this->timeout_warning_active_ = false;
    this->brightness_set_ = false;
#ifdef USE_BINARY_SENSOR
    if (this->switch_state_binary_sensor_ != nullptr)
      this->queue_job_(PedalJob::PEDAL_JOB_READ_SWITCH);
#endif
#ifdef USE_SELECT
    if (this->work_mode_select_ != nullptr)
      this->queue_job_(PedalJob::PEDAL_JOB_READ_WORK_MODE);
#endif
  }
  this->status_clear_warning();
}

void M5ChainPedal::on_request_timeout(uint8_t index, uint8_t command) {
  // Settings and LED values are kept and resent on the next poll; a missed reading is simply dropped.
  const PedalJob job = this->active_job_;
  this->active_job_ = PedalJob::PEDAL_JOB_COUNT;
  const bool reading = job == PedalJob::PEDAL_JOB_READ_BUTTON || job == PedalJob::PEDAL_JOB_READ_SWITCH ||
                       job == PedalJob::PEDAL_JOB_READ_WORK_MODE;
  if (job != PedalJob::PEDAL_JOB_COUNT && !reading)
    this->queue_job_(job);
  if (!this->timeout_warning_active_) {
    ESP_LOGW(TAG, "Timeout waiting for Chain Pedal response (index=%u, command=0x%02X)", index, command);
    this->timeout_warning_active_ = true;
  }
  this->status_set_warning();
}

}  // namespace esphome::m5_chain_pedal
