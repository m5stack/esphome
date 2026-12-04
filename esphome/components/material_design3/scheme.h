#pragma once

// Runtime colour-scheme switching for the Material 3 widgets.
//
// Every md3_* widget paints with styles that are generated once at build time
// and shared between all instances, so a scheme change has to rewrite those
// styles in place. `md3_scheme` does that with a table emitted by the Python
// code generator: one row per (style, colour property, role), plus the two
// role tables (light and dark).
//
// `lv_style_set_*` alone is not enough — widgets cache their resolved styles,
// so each touched style is followed by `lv_obj_report_style_change()`, which
// makes LVGL re-resolve and redraw every widget that uses it.

#include <cstdint>

#include <lvgl.h>

namespace esphome::material_design3 {
namespace scheme {

// The colour properties a scheme can rewrite. Only properties that md3 widgets
// actually drive from a theme role are listed.
enum Prop : uint8_t {
  BG_COLOR = 0,
  TEXT_COLOR,
  BORDER_COLOR,
  OUTLINE_COLOR,
  LINE_COLOR,
  ARC_COLOR,
  SHADOW_COLOR,
  DROP_SHADOW_COLOR,
  PROP_COUNT,
};

struct Entry {
  lv_style_t *style;
  uint8_t prop;
  uint8_t role;
};

/// Point the module at the generated tables. Called once from a static
/// initialiser in main.cpp, before any widget exists.
void configure(const Entry *entries, uint16_t count, const uint32_t *light, const uint32_t *dark, uint16_t roles);

/// Remember a widget. Every md3 widget calls this as it is created, and the
/// scheme walks from those roots when the colours a widget sets itself have to
/// change. The roots are needed because there is no way to reach the panel from
/// LVGL: ESPHome never registers its display as the default one, and the
/// display list can hand back a stub display whose screen holds nothing.
void note_widget(lv_obj_t *obj);

/// Rewrite every role colour in every registered style for ``dark`` or light.
void apply(bool dark);

/// Remap colours that widgets set themselves (YAML `bg_color:`/`text_color:`)
/// from one scheme's role values to the other's.
///
/// Every display is walked: ESPHome never calls `lv_display_set_default()`, so
/// `lv_screen_active()` has no display to work from, and an `LvglComponent`
/// reached through codegen can be a fresh instance whose own 240x240 stub
/// display is empty — the widgets live on whichever display the component
/// actually resized.
void remap_widgets(bool dark);

/// True while the dark scheme is applied. Widgets that render their own state
/// (a theme button's label) read this instead of keeping a second copy.
bool is_dark();

}  // namespace scheme
}  // namespace esphome::material_design3
