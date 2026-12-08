#pragma once

#include "esphome/core/defines.h"

#ifdef USE_MLX90640_CAMERA

#include <array>
#include <memory>
#include <vector>

#include "esphome/components/camera/buffer_impl.h"
#include "esphome/components/camera/camera.h"
#include "esphome/components/camera/encoder.h"
#include "esphome/core/helpers.h"

#include "mlx90640.h"

namespace esphome::mlx90640 {

/// One JPEG image. It keeps its own copy of the encoder's output, so a reader that holds it for a long time, such as
/// a connection that dropped while sending it, does not stop the next image.
class ThermalImage final : public camera::CameraImage {
 public:
  ~ThermalImage() override;
  uint8_t *get_data_buffer() override { return this->data_; }
  size_t get_data_length() override { return this->size_; }
  bool was_requested_by(camera::CameraRequester requester) const override {
    return (this->requesters_ & (1 << requester)) != 0;
  }
  /// Copies a JPEG in, growing the storage when it is larger than any before; false if memory ran out.
  bool store(const uint8_t *data, size_t size, uint8_t requesters);

 private:
  uint8_t *data_{nullptr};
  size_t capacity_{0};  // Must match the allocation of data_
  size_t size_{0};
  uint8_t requesters_{0};
};

class ThermalImageReader final : public camera::CameraImageReader {
 public:
  void set_image(std::shared_ptr<camera::CameraImage> image) override;
  size_t available() const override;
  uint8_t *peek_data_buffer() override;
  void consume_data(size_t consumed) override { this->offset_ += consumed; }
  void return_image() override { this->image_.reset(); }

 protected:
  std::shared_ptr<camera::CameraImage> image_;
  size_t offset_{0};
};

/// The sensor's image as a camera: each full image is enlarged with smooth interpolation, coloured from its coolest
/// to its warmest pixel and encoded as JPEG when Home Assistant asks for it.
class MLX90640Camera final : public camera::Camera {
 public:
  MLX90640Camera(MLX90640Component *parent, camera::Encoder *encoder, uint8_t scale, uint32_t idle_interval_ms)
      : parent_(parent), encoder_(encoder), idle_interval_ms_(idle_interval_ms), scale_(scale) {}
  void setup() override;
  void loop() override;
  void dump_config() override;

  void add_listener(camera::CameraListener *listener) override { this->listeners_.push_back(listener); }
  camera::CameraImageReader *create_image_reader() override { return new ThermalImageReader; }
  void request_image(camera::CameraRequester requester) override { this->single_requesters_ |= 1 << requester; }
  void start_stream(camera::CameraRequester requester) override;
  void stop_stream(camera::CameraRequester requester) override;

 protected:
  void render_();

  MLX90640Component *parent_;
  camera::Encoder *encoder_;
  std::unique_ptr<camera::BufferImpl> pixels_;
  /// Two images, so one still held by a reader leaves the other free.
  std::array<std::shared_ptr<ThermalImage>, 2> images_;
  std::vector<camera::CameraListener *> listeners_;
  camera::CameraImageSpec spec_{};
  /// An image is sent unrequested this often, 0 for never.
  uint32_t idle_interval_ms_;
  uint32_t last_sent_{0};
  uint32_t sent_image_count_{0};
  uint8_t scale_;
  uint8_t single_requesters_{0};
  uint8_t stream_requesters_{0};
};

}  // namespace esphome::mlx90640

#endif
