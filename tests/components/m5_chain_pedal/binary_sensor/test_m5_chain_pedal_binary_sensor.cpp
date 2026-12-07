#include "../pedal_bus.h"

namespace esphome::m5_chain_pedal::testing {

TEST(M5ChainPedalBinarySensorTest, PollReadsThePhysicalPedal) {
  MockUART uart;
  TestPedal pedal;
  binary_sensor::BinarySensor pressed;
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);
  pedal.set_pressed_binary_sensor(&pressed);

  pedal.poll_next_();
  ASSERT_EQ(uart.written.size(), 1u);
  EXPECT_EQ(uart.written[0], packet(cmd(PedalCommand::PEDAL_COMMAND_GET_BUTTON_STATE)));
  answer(uart, pedal, cmd(PedalCommand::PEDAL_COMMAND_GET_BUTTON_STATE), {1});
  EXPECT_TRUE(pressed.state);
}

TEST(M5ChainPedalBinarySensorTest, SwitchStateIsReadAtSetupThenFollowsEvents) {
  MockUART uart;
  M5ChainPedal pedal;
  binary_sensor::BinarySensor switch_state;
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);
  pedal.set_switch_state_binary_sensor(&switch_state);

  pedal.setup();
  // Reports are switched on first, then the switch state is read
  ASSERT_EQ(uart.written.size(), 1u);
  EXPECT_EQ(uart.written[0], packet(cmd(PedalCommand::PEDAL_COMMAND_SET_EVENT_MODE), {1}));
  answer(uart, pedal, cmd(PedalCommand::PEDAL_COMMAND_SET_EVENT_MODE), {1});
  ASSERT_EQ(uart.written.size(), 2u);
  EXPECT_EQ(uart.written[1], packet(cmd(PedalCommand::PEDAL_COMMAND_GET_SWITCH_STATE)));
  answer(uart, pedal, cmd(PedalCommand::PEDAL_COMMAND_GET_SWITCH_STATE), {0});
  EXPECT_FALSE(switch_state.state);

  // 0x0401, low byte first: the switch turned on
  uart.inject(packet(cmd(PedalCommand::PEDAL_COMMAND_EVENT_REPORT), {0x01, 0x04}));
  pedal.loop();
  EXPECT_TRUE(switch_state.state);
  uart.inject(packet(cmd(PedalCommand::PEDAL_COMMAND_EVENT_REPORT), {0x00, 0x04}));
  pedal.loop();
  EXPECT_FALSE(switch_state.state);
}

// An event from another module further down the chain is not ours
TEST(M5ChainPedalBinarySensorTest, IgnoresOtherIndexes) {
  MockUART uart;
  M5ChainPedal pedal;
  binary_sensor::BinarySensor switch_state;
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(2);
  pedal.set_switch_state_binary_sensor(&switch_state);

  uart.inject(packet(cmd(PedalCommand::PEDAL_COMMAND_EVENT_REPORT), {0x01, 0x04}));
  pedal.loop();
  EXPECT_FALSE(switch_state.has_state());
}

}  // namespace esphome::m5_chain_pedal::testing
