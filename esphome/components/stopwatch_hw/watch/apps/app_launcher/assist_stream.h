#pragma once

namespace watchha {
// UI posts under the same lock used by the ESPHome poll. A later page change
// cannot erase a pending exit. Never send API messages from the LVGL task.
struct AssistExit {
    bool pending = false;
    bool draining = false;
    void post() { pending = true; }
    bool take() {
        if (!pending) return false;
        pending = false;
        draining = true;
        return true;
    }
    bool hold(bool running) {
        if (!running) draining = false;
        return pending || draining;
    }
};
}  // namespace watchha
