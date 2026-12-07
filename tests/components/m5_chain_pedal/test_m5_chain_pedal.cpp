#include "pedal_bus.h"

namespace esphome::m5_chain_pedal::testing {

// The pedal keeps its own brightness (40 % from the factory), so it is pinned to full before the colours
TEST(M5ChainPedalTest, LedsGoOutAfterFullBrightness) {
  MockUART uart;
  M5ChainPedal pedal;
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);

  const uint8_t rgb[12] = {255, 0, 0, 0, 255, 0, 0, 0, 255, 1, 2, 3};
  pedal.set_leds(rgb);
  ASSERT_EQ(uart.written.size(), 1u);
  EXPECT_EQ(uart.written[0], packet(cmd(m5_chain_base::ChainCommand::CHAIN_COMMAND_SET_RGB_LIGHT), {100, 0}));

  answer(uart, pedal, cmd(m5_chain_base::ChainCommand::CHAIN_COMMAND_SET_RGB_LIGHT), {1});
  ASSERT_EQ(uart.written.size(), 2u);
  EXPECT_EQ(uart.written[1], packet(cmd(m5_chain_base::ChainCommand::CHAIN_COMMAND_SET_RGB_VALUE),
                                    {0, 4, 255, 0, 0, 0, 255, 0, 0, 0, 255, 1, 2, 3}));

  // Later colours skip the brightness
  answer(uart, pedal, cmd(m5_chain_base::ChainCommand::CHAIN_COMMAND_SET_RGB_VALUE), {1});
  const uint8_t off[12] = {};
  pedal.set_leds(off);
  step(pedal);
  ASSERT_EQ(uart.written.size(), 3u);
  EXPECT_EQ(uart.written[2][5], cmd(m5_chain_base::ChainCommand::CHAIN_COMMAND_SET_RGB_VALUE));
  EXPECT_FALSE(pedal.status_has_warning());
}

// The base retries twice; after that the pedal keeps the setting and sends it again
TEST(M5ChainPedalTest, UnansweredBrightnessIsSentAgain) {
  MockUART uart;
  M5ChainPedal pedal;
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);

  const uint8_t frame[PEDAL_LED_COUNT * 3]{};
  pedal.set_leds(frame);
  const auto brightness = packet(cmd(m5_chain_base::ChainCommand::CHAIN_COMMAND_SET_RGB_LIGHT), {100, 0});
  ASSERT_EQ(uart.written.size(), 1u);
  EXPECT_EQ(uart.written[0], brightness);

  // Three attempts of about 300 ms each, then the re-sent one
  for (int i = 0; i < 150 && std::count(uart.written.begin(), uart.written.end(), brightness) < 4; i++)
    step(pedal);
  EXPECT_EQ(std::count(uart.written.begin(), uart.written.end(), brightness), 4);
}

TEST(M5ChainPedalTest, WorkModeIsNotSaved) {
  MockUART uart;
  M5ChainPedal pedal;
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);

  pedal.set_work_mode(1);
  ASSERT_EQ(uart.written.size(), 1u);
  EXPECT_EQ(uart.written[0], packet(cmd(PedalCommand::PEDAL_COMMAND_SET_WORK_MODE), {1, 0}));
}

TEST(M5ChainPedalTest, RejectedSettingWarns) {
  MockUART uart;
  M5ChainPedal pedal;
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);

  pedal.set_work_mode(1);
  answer(uart, pedal, cmd(PedalCommand::PEDAL_COMMAND_SET_WORK_MODE), {0});
  EXPECT_TRUE(pedal.status_has_warning());
}

}  // namespace esphome::m5_chain_pedal::testing
