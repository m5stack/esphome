#pragma once

#include "esphome/core/component.h"
#include "esphome/core/defines.h"
#include "esphome/core/helpers.h"
#include "esphome/components/i2c/i2c.h"
#ifdef USE_SENSOR
#include "esphome/components/sensor/sensor.h"
#endif
#ifdef USE_TEXT_SENSOR
#include "esphome/components/text_sensor/text_sensor.h"
#endif
#ifdef USE_SWITCH
#include "esphome/components/switch/switch.h"
#endif
#ifdef USE_SELECT
#include "esphome/components/select/select.h"
#endif
#ifdef USE_NUMBER
#include "esphome/components/number/number.h"
#endif

namespace esphome::m5_unit_rollercan {

// I2C register map, from the M5Unit-Roller library (https://github.com/m5stack/M5Unit-Roller).
// Multi-byte values are little endian. Speeds are in 0.01 rpm, positions in 0.01 degree, currents in 0.01 mA.
enum : uint8_t {
  REG_OUTPUT = 0x00,            // 0 motor off, 1 on
  REG_MODE = 0x01,              // Mode
  REG_STALL_RESET = 0x0B,       // Write 1 to clear a stall
  REG_SYSTEM_STATUS = 0x0C,     // 0 standby, 1 running, 2 error
  REG_ERROR_CODE = 0x0D,        // Bit 0 over voltage, bit 1 stalled
  REG_STALL_PROTECTION = 0x0F,  // 0 off, 1 on
  REG_RGB_BRIGHTNESS = 0x12,    // 0 to 100
  REG_POSITION_MAX_CURRENT = 0x20,
  REG_RGB = 0x30,  // B, G, R, then the LED mode
  REG_RGB_MODE = 0x33,
  REG_VOLTAGE = 0x34,  // 0.01 V
  REG_TEMPERATURE = 0x38,
  REG_ENCODER = 0x3C,
  REG_SPEED = 0x40,
  REG_SPEED_MAX_CURRENT = 0x50,
  REG_SPEED_READBACK = 0x60,
  REG_SPEED_PID = 0x70,
  REG_POSITION_PID = 0xA0,
  REG_POSITION = 0x80,
  REG_POSITION_READBACK = 0x90,
  REG_CURRENT = 0xB0,
  REG_CURRENT_READBACK = 0xC0,
  REG_FIRMWARE_VERSION = 0xFE,
};

// What REG_MODE holds; the mode select lists them in this order, from 1
enum class Mode : uint8_t {
  MODE_SPEED = 1,
  MODE_POSITION = 2,
  MODE_CURRENT = 3,
  MODE_ENCODER = 4,
};

/// Hub for one M5Stack Unit RollerCAN: a brushless motor with its own driver, driven over I2C.
/// Numbers set the targets of each mode, and the unit holds them while the motor is switched off.
class M5UnitRollerCAN : public i2c::I2CDevice, public PollingComponent {
 public:
  void setup() override;
  void update() override;
  void dump_config() override;

#ifdef USE_SENSOR
  SUB_SENSOR(speed)
  SUB_SENSOR(position)
  SUB_SENSOR(current)
  SUB_SENSOR(voltage)
  SUB_SENSOR(temperature)
  SUB_SENSOR(encoder)
#endif
#ifdef USE_TEXT_SENSOR
  SUB_TEXT_SENSOR(status)
  SUB_TEXT_SENSOR(pid_result)
#endif
#ifdef USE_SWITCH
  SUB_SWITCH(motor)
  SUB_SWITCH(stall_protection)
#endif
#ifdef USE_SELECT
  SUB_SELECT(mode)
#endif
#ifdef USE_NUMBER
  /// Register a number that sets the 32-bit target at reg.
  void add_target_number(uint8_t reg, number::Number *number);
  void add_pid_number(uint8_t reg, number::Number *number);
#endif

  bool write_motor(bool on);
  bool write_stall_protection(bool on);
  bool write_mode(Mode mode);
  /// Write a speed, position or current target, given in rpm, degrees or mA.
  bool write_target(uint8_t reg, float value);
  bool write_led(uint8_t red, uint8_t green, uint8_t blue);
  bool reset_stall();
  /// PID coefficients use P/D * 100000 and I * 10000000, not the target scale.
  bool write_pid(uint8_t reg, float value);
  /// Restore RollerCAN light-load coefficients without saving to Flash or starting the motor.
  /// Both loops must use User-Def in the unit menu; I2C cannot select that preset.
  bool restore_pid();

 protected:
  /// Check the unit answers, then publish its settings and apply the ones the hub holds.
  bool connect_();
  bool read_settings_();
  bool read_readbacks_();
  bool write_u8_(uint8_t reg, uint8_t value);
  bool write_i32_(uint8_t reg, int32_t value);
  bool read_i32_(uint8_t reg, int32_t *value);
  bool write_led_();
  bool comm_result_(bool ok);
  bool can_write_pid_();
  bool read_pid_(uint8_t reg, uint8_t *data);
  bool read_pid_numbers_();
  bool verify_pid_(uint8_t reg, const uint8_t *expected);
  bool pid_result_(uint8_t result);

#ifdef USE_NUMBER
  struct TargetNumber {
    uint8_t reg;
    number::Number *number;
  };
  StaticVector<TargetNumber, 5> target_numbers_;
  StaticVector<TargetNumber, 6> pid_numbers_;
#endif

  uint8_t led_[3]{};  // R, G, B
  uint8_t firmware_version_{0};
  // Settings as last read, to publish only what changed; 0xFF before the first read
  uint8_t output_{0xFF};
  uint8_t mode_{0xFF};
  uint8_t stall_protection_{0xFF};
  uint8_t status_{0xFF};
  bool connected_{false};
  bool connected_once_{false};
  bool led_set_{false};
};

}  // namespace esphome::m5_unit_rollercan
