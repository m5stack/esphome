// SPDX-License-Identifier: MIT
#pragma once
#include <cstddef>

namespace esphome::voice_assistant {
// The native API carries no turn id in audio or stream-end packets. Only an
// open stream may consume an end. Reset at every turn, including follow-ups.
struct ReplyStream {
    bool open = false;
    bool ended = false;
    bool aborted = false;
    // Remain terminal across IDLE. Only the next accepted run opens the gate.
    constexpr bool abort() {
        const bool notify = accepting();
        aborted = true;
        open = false;
        ended = true;
        return notify;
    }
    constexpr void new_run() { aborted = false; reset(); }
    constexpr void reset() { open = false; ended = aborted; }
    constexpr bool start(bool expectingResponse) {
        if (!expectingResponse || open || ended) return false;
        open = true;
        return true;
    }
    constexpr bool accepting() const { return open && !ended; }
    constexpr bool finish() {
        if (!accepting()) return false;
        ended = true;
        return true;
    }
    constexpr bool follow_up(bool requested, std::size_t bytes) const {
        return !aborted && requested && ended && bytes != 0;
    }
};
}  // namespace esphome::voice_assistant
