#include "../pedal_bus.h"

namespace esphome::m5_chain_pedal::testing {

static const char *const CLICK_TYPES[] = {"click"};

TEST(M5ChainPedalEventTest, ClicksInBothWorkModes) {
  MockUART uart;
  M5ChainPedal pedal;
  event::Event click;
  click.set_event_types_static(CLICK_TYPES, 1);
  int clicks = 0;
  click.add_on_event_callback([&clicks](StringRef) { clicks++; });
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);
  pedal.set_click_event(&click);

  // Single click mode
  uart.inject(packet(cmd(PedalCommand::PEDAL_COMMAND_EVENT_REPORT), {0x00, 0x00}));
  pedal.loop();
  EXPECT_EQ(clicks, 1);
  // Switch mode: each click flips the switch
  uart.inject(packet(cmd(PedalCommand::PEDAL_COMMAND_EVENT_REPORT), {0x01, 0x04}));
  pedal.loop();
  EXPECT_EQ(clicks, 2);
}

TEST(M5ChainPedalEventTest, UnknownEventIsNotAClick) {
  MockUART uart;
  M5ChainPedal pedal;
  event::Event click;
  click.set_event_types_static(CLICK_TYPES, 1);
  int clicks = 0;
  click.add_on_event_callback([&clicks](StringRef) { clicks++; });
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);
  pedal.set_click_event(&click);

  uart.inject(packet(cmd(PedalCommand::PEDAL_COMMAND_EVENT_REPORT), {0x05, 0x02}));
  pedal.loop();
  EXPECT_EQ(clicks, 0);
}

}  // namespace esphome::m5_chain_pedal::testing
