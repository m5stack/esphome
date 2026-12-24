/*
 * SPDX-FileCopyrightText: 2026 M5Stack Technology CO LTD
 *
 * SPDX-License-Identifier: MIT
 */
#pragma once
#include <string_view>
#include "esphome/core/defines.h"

namespace common {

#ifdef ESPHOME_PROJECT_VERSION
inline constexpr std::string_view FirmwareVersion = ESPHOME_PROJECT_VERSION;
#else
inline constexpr std::string_view FirmwareVersion = "unversioned";
#endif

}
