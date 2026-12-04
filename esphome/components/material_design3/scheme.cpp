#include "scheme.h"

#include "esphome/core/hal.h"
#include "esphome/core/log.h"

namespace esphome::material_design3 {
namespace scheme {

ESPHOME_LOG_TAG(TAG, "md3_scheme");

namespace {

const Entry *g_entries{nullptr};
uint16_t g_count{0};
const uint32_t *g_light_table{nullptr};
const uint32_t *g_dark_table{nullptr};
uint16_t g_roles{0};
bool g_dark{false};
// Roots to walk: one per md3 widget. A duplicate is harmless (the second pass
// finds the colours already changed).
constexpr uint16_t MAX_ROOTS = 700;
lv_obj_t *g_roots[MAX_ROOTS]{};
uint16_t g_root_count{0};

void set_prop(const Entry &entry, uint32_t rgb) {
  const lv_color_t colour = lv_color_hex(rgb);
  switch (entry.prop) {
    case BG_COLOR:
      lv_style_set_bg_color(entry.style, colour);
      break;
    case TEXT_COLOR:
      lv_style_set_text_color(entry.style, colour);
      break;
    case BORDER_COLOR:
      lv_style_set_border_color(entry.style, colour);
      break;
    case OUTLINE_COLOR:
      lv_style_set_outline_color(entry.style, colour);
      break;
    case LINE_COLOR:
      lv_style_set_line_color(entry.style, colour);
      break;
    case ARC_COLOR:
      lv_style_set_arc_color(entry.style, colour);
      break;
    case SHADOW_COLOR:
      lv_style_set_shadow_color(entry.style, colour);
      break;
    case DROP_SHADOW_COLOR:
      lv_style_set_drop_shadow_color(entry.style, colour);
      break;
    default:
      break;
  }
}
}  // namespace

void note_widget(lv_obj_t *obj) {
  if (obj == nullptr || g_root_count >= MAX_ROOTS)
    return;
  g_roots[g_root_count++] = obj;
}

void configure(const Entry *entries, uint16_t count, const uint32_t *light, const uint32_t *dark, uint16_t roles) {
  g_entries = entries;
  g_count = count;
  g_light_table = light;
  g_dark_table = dark;
  g_roles = roles;
}

void apply(bool dark) {
  g_dark = dark;
  const uint32_t *table = dark ? g_dark_table : g_light_table;
  if (g_entries == nullptr || table == nullptr)
    return;
  // One report per style: the table is grouped by style at build time, so the
  // refresh happens when the style's last property has been rewritten.
  lv_style_t *last = nullptr;
  for (uint16_t i = 0; i < g_count; i++) {
    const Entry &entry = g_entries[i];
    if (entry.style == nullptr || entry.role >= g_roles)
      continue;
    if (last != nullptr && entry.style != last)
      lv_obj_report_style_change(last);
    set_prop(entry, table[entry.role]);
    last = entry.style;
  }
  if (last != nullptr)
    lv_obj_report_style_change(last);
  // Every widget, not only the ones whose style was touched above: LVGL keeps
  // a resolved-property cache per object and a widget can hold the same colour
  // through more than one style.
  lv_obj_report_style_change(nullptr);
  // The widget-level remap is a second pass: it needs the screen, which only
  // the caller has (see remap_widgets()).
  ESP_LOGI(TAG, "Colour scheme: %s (%u roles, %u style properties)",
           dark ? LOG_STR_LITERAL("dark") : LOG_STR_LITERAL("light"), (unsigned) g_roles, (unsigned) g_count);
}

namespace {

// The YAML sets plenty of colours directly (`bg_color: ${ha_surface}`, a
// label's `text_color`), and those live in each widget's own style rather than
// in a shared md3 style, so the table above cannot reach them. They are
// exactly the light role values, though, so the tree is walked once and any
// colour that still equals a light role is remapped to the dark one.
//
// The resolved getters are used rather than `lv_obj_get_local_style_prop`: the
// union in `lv_style_value_t` is what a widget's own style may not have set,
// and reading it for every object crashed on the host build.

struct ColourGetter {
  lv_color_t (*get)(const lv_obj_t *);
  void (*set)(lv_obj_t *, lv_color_t);
};

// Only the default state: LVGL 9.6 has no state-aware style getter, so a colour
// that lives purely in a checked/selected style is not read here. Those are
// shared md3 styles, which the table above already rewrites.

lv_color_t get_bg(const lv_obj_t *o) { return lv_obj_get_style_bg_color(o, LV_PART_MAIN); }
lv_color_t get_text(const lv_obj_t *o) { return lv_obj_get_style_text_color(o, LV_PART_MAIN); }
void set_bg(lv_obj_t *obj, lv_color_t c) { lv_obj_set_style_bg_color(obj, c, LV_PART_MAIN); }
void set_text(lv_obj_t *obj, lv_color_t c) { lv_obj_set_style_text_color(obj, c, LV_PART_MAIN); }
const ColourGetter GETTERS[] = {
    {get_bg, set_bg},
    {get_text, set_text},
};

bool same(const lv_color_t &a, uint32_t rgb) {
  return a.red == ((rgb >> 16) & 0xFF) && a.green == ((rgb >> 8) & 0xFF) && a.blue == (rgb & 0xFF);
}

uint32_t remap_tree(lv_obj_t *obj, const uint32_t *from, const uint32_t *to, uint16_t roles) {
  if (obj == nullptr)
    return 0;
  uint32_t changed = 0;
  for (const auto &getter : GETTERS) {
    const lv_color_t current = getter.get(obj);
    for (uint16_t r = 0; r < roles; r++) {
      if (from[r] == to[r] || !same(current, from[r]))
        continue;
      getter.set(obj, lv_color_hex(to[r]));
      changed++;
      break;
    }
  }
  const uint32_t count = lv_obj_get_child_count(obj);
  for (uint32_t i = 0; i < count; i++)
    changed += remap_tree(lv_obj_get_child(obj, i), from, to, roles);
  return changed;
}
}  // namespace

void remap_widgets(bool dark) {
  // Switching to dark rewrites light values, and switching back rewrites the
  // dark ones: with `from` always the light table the way back was a no-op.
  const uint32_t *from = dark ? g_light_table : g_dark_table;
  const uint32_t *to = dark ? g_dark_table : g_light_table;
  if (from == nullptr || to == nullptr)
    return;

  uint32_t changed = 0;
  // Walk up from a registered widget to the tree's root first: the widget's own
  // coordinates are not reliable at this point, but its ancestry is.
  // Walk every root's tree. Duplicates cost time but change nothing, and a
  // scheme switch is a one-off on a tap — cheaper than a dedupe table.
  for (uint16_t i = 0; i < g_root_count; i++) {
    lv_obj_t *root = g_roots[i];
    if (root == nullptr)
      continue;
    while (lv_obj_get_parent(root) != nullptr)
      root = lv_obj_get_parent(root);
    changed += remap_tree(root, from, to, g_roles);
  }
  if (changed > 0) {
    ESP_LOGI(TAG, "Colour scheme: %u widget colours remapped to %s", (unsigned) changed,
             dark ? LOG_STR_LITERAL("dark") : LOG_STR_LITERAL("light"));
  }
}

bool is_dark() { return g_dark; }

}  // namespace scheme
}  // namespace esphome::material_design3
