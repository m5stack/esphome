#include "mlx90640_camera.h"

#ifdef USE_MLX90640_CAMERA

#include <algorithm>
#include <cstring>

#include "esphome/core/application.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

namespace esphome::mlx90640 {

ESPHOME_LOG_TAG(TAG, "mlx90640.camera");

/// JPEG storage grows in steps of this size, so an image a little larger than the last does not allocate again.
static constexpr size_t STORAGE_STEP = 1024;

/// Temperature span the colours cover at least, so the sensor's noise does not fill the palette in an even scene.
static constexpr float MIN_COLOR_SPAN = 2.0f;

ThermalImage::~ThermalImage() {
  if (this->data_ != nullptr)
    RAMAllocator<uint8_t>().deallocate(this->data_, this->capacity_);
}

bool ThermalImage::store(const uint8_t *data, size_t size, uint8_t requesters) {
  if (size > this->capacity_) {
    RAMAllocator<uint8_t> allocator;
    const size_t capacity = (size + STORAGE_STEP - 1) / STORAGE_STEP * STORAGE_STEP;
    uint8_t *grown = allocator.allocate(capacity);
    if (grown == nullptr)
      return false;
    if (this->data_ != nullptr)
      allocator.deallocate(this->data_, this->capacity_);
    this->data_ = grown;
    this->capacity_ = capacity;
  }
  std::memcpy(this->data_, data, size);
  this->size_ = size;
  this->requesters_ = requesters;
  return true;
}

void ThermalImageReader::set_image(std::shared_ptr<camera::CameraImage> image) {
  this->image_ = std::move(image);
  this->offset_ = 0;
}

size_t ThermalImageReader::available() const {
  return this->image_ == nullptr ? 0 : this->image_->get_data_length() - this->offset_;
}

uint8_t *ThermalImageReader::peek_data_buffer() { return this->image_->get_data_buffer() + this->offset_; }

void MLX90640Camera::setup() {
  this->spec_ = {static_cast<uint16_t>(COLUMNS * this->scale_), static_cast<uint16_t>(ROWS * this->scale_),
                 camera::PIXEL_FORMAT_BGR888};
  this->pixels_ = make_unique<camera::BufferImpl>(&this->spec_);
  if (this->pixels_->get_data_buffer() == nullptr) {
    this->mark_failed(LOG_STR("Not enough memory for the image"));
    return;
  }
  for (auto &image : this->images_)
    image = std::make_shared<ThermalImage>();
}

void MLX90640Camera::start_stream(camera::CameraRequester requester) {
  for (auto *listener : this->listeners_)
    listener->on_stream_start();
  this->stream_requesters_ |= 1 << requester;
}

void MLX90640Camera::stop_stream(camera::CameraRequester requester) {
  for (auto *listener : this->listeners_)
    listener->on_stream_stop();
  this->stream_requesters_ &= ~(1 << requester);
}

void MLX90640Camera::loop() {
  const uint32_t image_count = this->parent_->get_image_count();
  if (image_count == 0)
    return;
  const uint32_t now = App.get_loop_component_start_time();
  if (this->idle_interval_ms_ != 0 && now - this->last_sent_ >= this->idle_interval_ms_)
    this->single_requesters_ |= 1 << camera::IDLE;
  // A single request takes the latest image; a stream waits for a new one.
  if (this->single_requesters_ == 0 && (this->stream_requesters_ == 0 || image_count == this->sent_image_count_))
    return;
  // An image still held by a reader is left alone; the other one takes the new image.
  std::shared_ptr<ThermalImage> *slot = nullptr;
  for (auto &image : this->images_) {
    if (image.use_count() == 1) {
      slot = &image;
      break;
    }
  }
  if (slot == nullptr)
    return;

  this->render_();
  switch (this->encoder_->encode_pixels(&this->spec_, this->pixels_.get())) {
    case camera::ENCODER_ERROR_SUCCESS:
      break;
    case camera::ENCODER_ERROR_CONFIGURATION:
      this->mark_failed(LOG_STR("JPEG encoding failed"));
      return;
    default:
      // The encoder grew its buffer or skipped the image; try again on the next loop.
      return;
  }
  camera::EncoderBuffer *jpeg = this->encoder_->get_output_buffer();
  if (!(*slot)->store(jpeg->get_data(), jpeg->get_size(), this->single_requesters_ | this->stream_requesters_)) {
    this->status_set_warning(LOG_STR("Not enough memory for the image"));
    return;
  }
  this->status_clear_warning();
  this->single_requesters_ = 0;
  this->sent_image_count_ = image_count;
  this->last_sent_ = now;
  ESP_LOGV(TAG, "Image %" PRIu32 ": %zu bytes", image_count, (*slot)->get_data_length());
  for (auto *listener : this->listeners_)
    listener->on_camera_image(*slot);
}

void MLX90640Camera::render_() {
  const auto &temperatures = this->parent_->get_temperatures();
  float low = this->parent_->get_min_temperature();
  float high = this->parent_->get_max_temperature();
  if (high - low < MIN_COLOR_SPAN) {
    const float middle = (low + high) / 2;
    low = middle - MIN_COLOR_SPAN / 2;
    high = middle + MIN_COLOR_SPAN / 2;
  }
  const float to_fraction = 1 / (high - low);
  const float step = 1.0f / this->scale_;
  uint8_t *out = this->pixels_->get_data_buffer();
  for (uint16_t y = 0; y < this->spec_.height; y++) {
    // Each output pixel samples the sensor at its centre, between the four nearest sensor pixels.
    const float source_y = clamp((y + 0.5f) * step - 0.5f, 0.0f, ROWS - 1.0f);
    const uint8_t row = std::min<uint8_t>(source_y, ROWS - 2);
    const float row_weight = source_y - row;
    const float *top = &temperatures[row * COLUMNS];
    const float *bottom = top + COLUMNS;
    for (uint16_t x = 0; x < this->spec_.width; x++) {
      const float source_x = clamp((x + 0.5f) * step - 0.5f, 0.0f, COLUMNS - 1.0f);
      const uint8_t column = std::min<uint8_t>(source_x, COLUMNS - 2);
      const float column_weight = source_x - column;
      const float upper = top[column] + (top[column + 1] - top[column]) * column_weight;
      const float lower = bottom[column] + (bottom[column + 1] - bottom[column]) * column_weight;
      const float temperature = upper + (lower - upper) * row_weight;
      const uint32_t color = thermal_color((temperature - low) * to_fraction);
      *out++ = color;        // blue
      *out++ = color >> 8;   // green
      *out++ = color >> 16;  // red
    }
  }
}

void MLX90640Camera::dump_config() {
  ESP_LOGCONFIG(TAG,
                "MLX90640 camera:\n"
                "  Image size: %u x %u\n"
                "  Idle interval: %" PRIu32 " ms",
                this->spec_.width, this->spec_.height, this->idle_interval_ms_);
  this->encoder_->dump_config();
}

}  // namespace esphome::mlx90640

#endif
