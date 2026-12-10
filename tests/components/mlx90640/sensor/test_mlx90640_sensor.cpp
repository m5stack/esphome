#include <gtest/gtest.h>

#include <algorithm>
#include <iterator>

#include "esphome/components/mlx90640/mlx90640.h"
#include "esphome/core/application.h"
#include "../mlx90640_bus.h"
#include "../mlx90640_fixture.h"

namespace esphome::mlx90640::testing {

static void run_loops(MLX90640Component &hub, uint32_t &now, int passes) {
  for (int i = 0; i < passes; i++) {
    now += 200;
    LoopBlockingGuard guard{nullptr, nullptr, now};
    hub.loop();
  }
}

TEST(MLX90640SensorTest, UpdatePublishesEachImageOnce) {
  MLX90640Bus bus;
  std::copy(std::begin(EE), std::end(EE), bus.eeprom.begin());
  MLX90640Component hub;
  sensor::Sensor min, max, average, ambient;
  hub.set_i2c_bus(&bus);
  hub.set_i2c_address(0x33);
  hub.set_min_temperature_sensor(&min);
  hub.set_max_temperature_sensor(&max);
  hub.set_average_temperature_sensor(&average);
  hub.set_ambient_temperature_sensor(&ambient);
  int published = 0;
  max.add_on_state_callback([&published](float) { published++; });
  uint32_t now = 1000;
  hub.setup();

  hub.update();
  EXPECT_FALSE(max.has_state()) << "no image yet";

  bus.finish_subpage(F0);
  run_loops(hub, now, 3);
  bus.finish_subpage(F1);
  run_loops(hub, now, 3);
  hub.update();
  EXPECT_FLOAT_EQ(min.state, hub.get_min_temperature());
  EXPECT_FLOAT_EQ(max.state, hub.get_max_temperature());
  EXPECT_FLOAT_EQ(average.state, hub.get_average_temperature());
  EXPECT_NEAR(ambient.state, EXPECTED_AMBIENT[1], 0.001f);
  EXPECT_EQ(published, 1);

  hub.update();
  EXPECT_EQ(published, 1) << "the same image is not published twice";
}

}  // namespace esphome::mlx90640::testing
