#include "../pedal_bus.h"

namespace esphome::m5_chain_pedal::testing {

class WorkModeSelect : public select::Select {
 public:
  void control(size_t) override {}
};

TEST(M5ChainPedalSelectTest, ShowsTheModeReadAtSetup) {
  MockUART uart;
  M5ChainPedal pedal;
  WorkModeSelect mode;
  mode.traits.set_options({"Single click", "Switch"});
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);
  pedal.set_work_mode_select(&mode);

  pedal.setup();
  ASSERT_EQ(uart.written.size(), 1u);
  EXPECT_EQ(uart.written[0], packet(cmd(PedalCommand::PEDAL_COMMAND_GET_WORK_MODE)));
  answer(uart, pedal, cmd(PedalCommand::PEDAL_COMMAND_GET_WORK_MODE), {1});
  EXPECT_EQ(mode.active_index().value_or(99), 1u);
}

TEST(M5ChainPedalSelectTest, PublishesOnlyWhenThePedalAccepts) {
  MockUART uart;
  M5ChainPedal pedal;
  WorkModeSelect mode;
  mode.traits.set_options({"Single click", "Switch"});
  pedal.set_uart_parent(&uart);
  pedal.set_chain_index(INDEX);
  pedal.set_work_mode_select(&mode);

  pedal.set_work_mode(1);
  EXPECT_FALSE(mode.has_state());
  answer(uart, pedal, cmd(PedalCommand::PEDAL_COMMAND_SET_WORK_MODE), {1});
  EXPECT_EQ(mode.active_index().value_or(99), 1u);
}

}  // namespace esphome::m5_chain_pedal::testing
