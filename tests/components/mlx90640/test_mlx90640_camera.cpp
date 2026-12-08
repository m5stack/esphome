#include <gtest/gtest.h>

#include <algorithm>
#include <memory>
#include <vector>

#include "esphome/components/mlx90640/mlx90640_camera.h"
#include "esphome/core/application.h"
#include "mlx90640_bus.h"
#include "mlx90640_fixture.h"

namespace esphome::mlx90640::testing {

class FakeEncoderBuffer final : public camera::EncoderBuffer {
 public:
  bool set_buffer_size(size_t size) override {
    this->data_.resize(std::max(this->data_.size(), size));
    this->size_ = size;
    return true;
  }
  uint8_t *get_data() const override { return const_cast<uint8_t *>(this->data_.data()); }
  size_t get_size() const override { return this->size_; }
  size_t get_max_size() const override { return this->data_.size(); }

 protected:
  std::vector<uint8_t> data_;
  size_t size_{0};
};

/// Keeps a copy of the pixels instead of encoding them, and fills its output with the number of the image.
class FakeEncoder final : public camera::Encoder {
 public:
  camera::EncoderError encode_pixels(camera::CameraImageSpec *spec, camera::Buffer *pixels) override {
    this->spec = *spec;
    this->pixels.assign(pixels->get_data_buffer(), pixels->get_data_buffer() + pixels->get_data_length());
    this->encoded++;
    this->output.set_buffer_size(16);
    std::fill_n(this->output.get_data(), 16, static_cast<uint8_t>(this->encoded));
    return camera::ENCODER_ERROR_SUCCESS;
  }
  camera::EncoderBuffer *get_output_buffer() override { return &this->output; }
  void dump_config() override {}

  FakeEncoderBuffer output;
  camera::CameraImageSpec spec{};
  std::vector<uint8_t> pixels;
  int encoded{0};
};

class ImageListener final : public camera::CameraListener {
 public:
  void on_camera_image(const std::shared_ptr<camera::CameraImage> &image) override { this->images.push_back(image); }
  std::vector<std::shared_ptr<camera::CameraImage>> images;
};

/// Only one camera may exist at a time; each test makes its own.
struct CameraSlot : camera::Camera {
  static void clear() { global_camera = nullptr; }
};

class MLX90640CameraTest : public ::testing::Test {
 protected:
  void SetUp() override {
    CameraSlot::clear();
    std::copy(std::begin(EE), std::end(EE), this->bus_.eeprom.begin());
    this->hub_.set_i2c_bus(&this->bus_);
    this->hub_.set_i2c_address(0x33);
    this->hub_.setup();
  }

  std::unique_ptr<MLX90640Camera> make_camera_(uint8_t scale, uint32_t idle_interval_ms) {
    auto camera = std::make_unique<MLX90640Camera>(&this->hub_, &this->encoder_, scale, idle_interval_ms);
    camera->setup();
    camera->add_listener(&this->listener_);
    return camera;
  }

  void finish_image_() {
    for (const uint16_t *frame : {F0, F1}) {
      this->bus_.finish_subpage(frame);
      for (int i = 0; i < 3; i++)
        this->loop_(this->hub_);
    }
  }

  void loop_(Component &component) {
    this->now_ += 200;
    LoopBlockingGuard guard{nullptr, nullptr, this->now_};
    component.loop();
  }

  MLX90640Bus bus_;
  MLX90640Component hub_;
  FakeEncoder encoder_;
  ImageListener listener_;
  uint32_t now_{1000};
};

TEST_F(MLX90640CameraTest, SingleRequestGetsTheLatestImageOnce) {
  auto camera = this->make_camera_(4, 0);
  camera->request_image(camera::API_REQUESTER);
  this->loop_(*camera);
  EXPECT_TRUE(this->listener_.images.empty()) << "no image read yet";

  this->finish_image_();
  this->loop_(*camera);
  ASSERT_EQ(this->listener_.images.size(), 1u);
  EXPECT_TRUE(this->listener_.images[0]->was_requested_by(camera::API_REQUESTER));
  EXPECT_FALSE(this->listener_.images[0]->was_requested_by(camera::IDLE));
  EXPECT_EQ(this->listener_.images[0]->get_data_length(), 16u);
  EXPECT_EQ(this->encoder_.spec.width, 128);
  EXPECT_EQ(this->encoder_.spec.height, 96);
  this->listener_.images.clear();

  this->loop_(*camera);
  EXPECT_TRUE(this->listener_.images.empty());
}

TEST_F(MLX90640CameraTest, StreamSendsEachNewImage) {
  auto camera = this->make_camera_(4, 0);
  this->finish_image_();
  camera->start_stream(camera::API_REQUESTER);
  this->loop_(*camera);
  this->listener_.images.clear();
  this->loop_(*camera);
  EXPECT_TRUE(this->listener_.images.empty()) << "waits for a new image";

  this->finish_image_();
  this->loop_(*camera);
  EXPECT_EQ(this->listener_.images.size(), 1u);
  this->listener_.images.clear();

  camera->stop_stream(camera::API_REQUESTER);
  this->finish_image_();
  this->loop_(*camera);
  EXPECT_TRUE(this->listener_.images.empty());
}

TEST_F(MLX90640CameraTest, ImageBeingSentIsNotOverwritten) {
  auto camera = this->make_camera_(4, 0);
  this->finish_image_();
  camera->request_image(camera::API_REQUESTER);
  this->loop_(*camera);
  ASSERT_EQ(this->listener_.images.size(), 1u);

  // The listener still holds the first image, as a connection that dropped while sending it does until it times
  // out. The next image goes to the other one.
  camera->request_image(camera::API_REQUESTER);
  this->loop_(*camera);
  ASSERT_EQ(this->listener_.images.size(), 2u);
  EXPECT_EQ(this->listener_.images[0]->get_data_buffer()[0], 1);
  EXPECT_EQ(this->listener_.images[1]->get_data_buffer()[0], 2);
  EXPECT_EQ(this->listener_.images[1]->get_data_length(), 16u);

  // With both held, the camera waits.
  camera->request_image(camera::API_REQUESTER);
  this->loop_(*camera);
  EXPECT_EQ(this->encoder_.encoded, 2);
  this->listener_.images.erase(this->listener_.images.begin() + 1);
  this->loop_(*camera);
  EXPECT_EQ(this->encoder_.encoded, 3);
  EXPECT_EQ(this->listener_.images[0]->get_data_buffer()[0], 1);
  EXPECT_EQ(this->listener_.images[1]->get_data_buffer()[0], 3);
}

TEST_F(MLX90640CameraTest, IdleImagesAreSentUnrequested) {
  auto camera = this->make_camera_(4, 10000);
  this->finish_image_();
  this->now_ = 20000;
  this->loop_(*camera);
  ASSERT_EQ(this->listener_.images.size(), 1u);
  EXPECT_TRUE(this->listener_.images[0]->was_requested_by(camera::IDLE));
  this->listener_.images.clear();

  this->now_ += 5000;
  this->loop_(*camera);
  EXPECT_TRUE(this->listener_.images.empty());
  this->now_ += 5000;
  this->loop_(*camera);
  EXPECT_EQ(this->listener_.images.size(), 1u);
}

TEST_F(MLX90640CameraTest, ColoursRunFromTheCoolestToTheWarmestPixel) {
  auto camera = this->make_camera_(1, 0);
  this->finish_image_();
  camera->request_image(camera::API_REQUESTER);
  this->loop_(*camera);
  ASSERT_EQ(this->encoder_.pixels.size(), PIXELS * 3u);
  const auto &temperatures = this->hub_.get_temperatures();
  const auto coolest = std::min_element(temperatures.begin(), temperatures.end()) - temperatures.begin();
  const auto warmest = std::max_element(temperatures.begin(), temperatures.end()) - temperatures.begin();
  // Blue, green, red.
  EXPECT_EQ(this->encoder_.pixels[coolest * 3], 0);
  EXPECT_EQ(this->encoder_.pixels[coolest * 3 + 2], 0);
  EXPECT_EQ(this->encoder_.pixels[warmest * 3], 255);
  EXPECT_EQ(this->encoder_.pixels[warmest * 3 + 2], 255);
}

}  // namespace esphome::mlx90640::testing
