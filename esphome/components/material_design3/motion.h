#pragma once

#include <cstdint>

#include <lvgl.h>

namespace esphome::material_design3 {
namespace motion {

// M3 emphasized easing set. LVGL has no cubic-bezier style property, so the
// curves are installed on each lv_anim_t through its custom path callback.
enum class Curve : uint8_t {
  EMPHASIZED,
  EMPHASIZED_DECELERATE,
  EMPHASIZED_ACCELERATE,
  STANDARD,
  STANDARD_DECELERATE,
  STANDARD_ACCELERATE,
};

inline void set_path(lv_anim_t *anim, Curve curve) {
  float x1;
  float y1;
  float x2;
  float y2;
  switch (curve) {
    case Curve::EMPHASIZED:
      x1 = 0.2F;
      y1 = 0.0F;
      x2 = 0.0F;
      y2 = 1.0F;
      break;
    case Curve::EMPHASIZED_DECELERATE:
      x1 = 0.05F;
      y1 = 0.7F;
      x2 = 0.1F;
      y2 = 1.0F;
      break;
    case Curve::EMPHASIZED_ACCELERATE:
      x1 = 0.3F;
      y1 = 0.0F;
      x2 = 0.8F;
      y2 = 0.15F;
      break;
    case Curve::STANDARD_DECELERATE:
      x1 = 0.0F;
      y1 = 0.0F;
      x2 = 0.0F;
      y2 = 1.0F;
      break;
    case Curve::STANDARD_ACCELERATE:
      x1 = 0.3F;
      y1 = 0.0F;
      x2 = 1.0F;
      y2 = 1.0F;
      break;
    case Curve::STANDARD:
    default:
      x1 = 0.2F;
      y1 = 0.0F;
      x2 = 0.0F;
      y2 = 1.0F;
      break;
  }
  lv_anim_set_path_cb(anim, lv_anim_path_custom_bezier3);
  anim->parameter.bezier3 = lv_anim_bezier3_para_t{
      static_cast<int16_t>(LV_BEZIER_VAL_FLOAT(x1)),
      static_cast<int16_t>(LV_BEZIER_VAL_FLOAT(y1)),
      static_cast<int16_t>(LV_BEZIER_VAL_FLOAT(x2)),
      static_cast<int16_t>(LV_BEZIER_VAL_FLOAT(y2)),
  };
}

inline void knob_pad_exec(void *var, int32_t value) {
  lv_obj_set_style_pad_all(static_cast<lv_obj_t *>(var), value, LV_PART_KNOB);
}

inline void animate_knob_pad(lv_obj_t *obj, int32_t target, uint32_t duration, Curve curve) {
  lv_anim_delete(obj, knob_pad_exec);
  lv_anim_t anim;
  lv_anim_init(&anim);
  lv_anim_set_var(&anim, obj);
  lv_anim_set_exec_cb(&anim, knob_pad_exec);
  lv_anim_set_values(&anim, lv_obj_get_style_pad_left(obj, LV_PART_KNOB), target);
  lv_anim_set_duration(&anim, duration);
  set_path(&anim, curve);
  lv_anim_start(&anim);
}

inline void knob_pad_x_exec(void *var, int32_t value) {
  auto *obj = static_cast<lv_obj_t *>(var);
  lv_obj_set_style_pad_left(obj, value, LV_PART_KNOB);
  lv_obj_set_style_pad_right(obj, value, LV_PART_KNOB);
}

inline void animate_knob_pad_x(lv_obj_t *obj, int32_t target, uint32_t duration, Curve curve) {
  lv_anim_delete(obj, knob_pad_x_exec);
  lv_anim_t anim;
  lv_anim_init(&anim);
  lv_anim_set_var(&anim, obj);
  lv_anim_set_exec_cb(&anim, knob_pad_x_exec);
  lv_anim_set_values(&anim, lv_obj_get_style_pad_left(obj, LV_PART_KNOB), target);
  lv_anim_set_duration(&anim, duration);
  set_path(&anim, curve);
  lv_anim_start(&anim);
}

#if LV_USE_BAR
inline void bar_exec(void *var, int32_t value) { lv_bar_set_value(static_cast<lv_obj_t *>(var), value, LV_ANIM_OFF); }

inline void animate_bar(lv_obj_t *obj, int32_t target, uint32_t duration, Curve curve) {
  lv_anim_delete(obj, bar_exec);
  lv_anim_t anim;
  lv_anim_init(&anim);
  lv_anim_set_var(&anim, obj);
  lv_anim_set_exec_cb(&anim, bar_exec);
  lv_anim_set_values(&anim, lv_bar_get_value(obj), target);
  lv_anim_set_duration(&anim, duration);
  set_path(&anim, curve);
  lv_anim_start(&anim);
}

#endif  // LV_USE_BAR

#if LV_USE_ARC
inline void arc_exec(void *var, int32_t value) { lv_arc_set_value(static_cast<lv_obj_t *>(var), value); }

inline void animate_arc(lv_obj_t *obj, int32_t target, uint32_t duration, Curve curve) {
  lv_anim_delete(obj, arc_exec);
  lv_anim_t anim;
  lv_anim_init(&anim);
  lv_anim_set_var(&anim, obj);
  lv_anim_set_exec_cb(&anim, arc_exec);
  lv_anim_set_values(&anim, lv_arc_get_value(obj), target);
  lv_anim_set_duration(&anim, duration);
  set_path(&anim, curve);
  lv_anim_start(&anim);
}

#endif  // LV_USE_ARC

// State-layer fades are style transitions: LVGL can tween the changed style
// properties when a state is added or removed, which covers hover, press and
// checked in one place. The legacy M3 duration set uses short fades here; the
// easy-out path is the closest fixed path available to a transition descriptor.
inline void add_state_transition(lv_style_t *style) {
  static const lv_style_prop_t props[] = {LV_STYLE_BG_COLOR,     LV_STYLE_BG_OPA,     LV_STYLE_BG_IMAGE_OPA,
                                          LV_STYLE_BORDER_COLOR, LV_STYLE_BORDER_OPA, 0};
  static lv_style_transition_dsc_t transition;
  static bool initialized = false;
  if (!initialized) {
    lv_style_transition_dsc_init(&transition, props, lv_anim_path_ease_out, 150, 0, nullptr);
    initialized = true;
  }
  lv_style_set_transition(style, &transition);
}

inline void snackbar_y_exec(void *var, int32_t value) { lv_obj_set_y(static_cast<lv_obj_t *>(var), value); }

inline void snackbar_opa_exec(void *var, int32_t value) {
  lv_obj_set_style_opa(static_cast<lv_obj_t *>(var), static_cast<lv_opa_t>(value), LV_PART_MAIN);
}

// The final y offset is stored in the object's user data at creation so the
// show/hide actions can return to the configured position, not just the
// default -24 dp.
inline int32_t snackbar_target_y(lv_obj_t *obj) {
  const auto stored = reinterpret_cast<intptr_t>(lv_obj_get_user_data(obj));
  return stored == 0 ? -24 : static_cast<int32_t>(stored - 1);
}

inline void snackbar_hide_completed(lv_anim_t *anim) {
  auto *obj = static_cast<lv_obj_t *>(anim->var);
  // Leave the object at its normal position and opacity so a plain
  // `lvgl.obj.update: {hidden: false}` still shows it in the right place.
  lv_obj_set_y(obj, snackbar_target_y(obj));
  lv_obj_set_style_opa(obj, LV_OPA_COVER, LV_PART_MAIN);
  lv_obj_add_flag(obj, LV_OBJ_FLAG_HIDDEN);
}

inline void snackbar_show(lv_obj_t *obj, int32_t offset, uint32_t duration, Curve curve) {
  lv_obj_remove_flag(obj, LV_OBJ_FLAG_HIDDEN);
  lv_obj_move_foreground(obj);
  lv_anim_delete(obj, snackbar_y_exec);
  lv_anim_delete(obj, snackbar_opa_exec);
  const int32_t target = snackbar_target_y(obj);
  lv_obj_set_style_opa(obj, LV_OPA_TRANSP, LV_PART_MAIN);
  lv_obj_set_y(obj, target + offset);

  lv_anim_t y_anim;
  lv_anim_init(&y_anim);
  lv_anim_set_var(&y_anim, obj);
  lv_anim_set_exec_cb(&y_anim, snackbar_y_exec);
  lv_anim_set_values(&y_anim, target + offset, target);
  lv_anim_set_duration(&y_anim, duration);
  set_path(&y_anim, curve);
  lv_anim_start(&y_anim);

  lv_anim_t opa_anim;
  lv_anim_init(&opa_anim);
  lv_anim_set_var(&opa_anim, obj);
  lv_anim_set_exec_cb(&opa_anim, snackbar_opa_exec);
  lv_anim_set_values(&opa_anim, LV_OPA_TRANSP, LV_OPA_COVER);
  lv_anim_set_duration(&opa_anim, duration);
  set_path(&opa_anim, curve);
  lv_anim_start(&opa_anim);
}

inline void snackbar_hide(lv_obj_t *obj, int32_t offset, uint32_t duration, Curve curve) {
  lv_anim_delete(obj, snackbar_y_exec);
  lv_anim_delete(obj, snackbar_opa_exec);
  const int32_t target = snackbar_target_y(obj);
  const int32_t current_y = lv_obj_get_style_translate_y(obj, LV_PART_MAIN);

  lv_anim_t y_anim;
  lv_anim_init(&y_anim);
  lv_anim_set_var(&y_anim, obj);
  lv_anim_set_exec_cb(&y_anim, snackbar_y_exec);
  lv_anim_set_values(&y_anim, current_y, target + offset);
  lv_anim_set_duration(&y_anim, duration);
  lv_anim_set_completed_cb(&y_anim, snackbar_hide_completed);
  set_path(&y_anim, curve);
  lv_anim_start(&y_anim);

  lv_anim_t opa_anim;
  lv_anim_init(&opa_anim);
  lv_anim_set_var(&opa_anim, obj);
  lv_anim_set_exec_cb(&opa_anim, snackbar_opa_exec);
  lv_anim_set_values(&opa_anim, lv_obj_get_style_opa(obj, LV_PART_MAIN), LV_OPA_TRANSP);
  lv_anim_set_duration(&opa_anim, duration);
  set_path(&opa_anim, curve);
  lv_anim_start(&opa_anim);
}

inline void overlay_y_exec(void *var, int32_t value) {
  lv_obj_set_style_translate_y(static_cast<lv_obj_t *>(var), value, LV_PART_MAIN);
}

inline void overlay_opa_exec(void *var, int32_t value) {
  lv_obj_set_style_opa(static_cast<lv_obj_t *>(var), static_cast<lv_opa_t>(value), LV_PART_MAIN);
}

inline void overlay_hide_completed(lv_anim_t *anim) {
  auto *obj = static_cast<lv_obj_t *>(anim->var);
  const auto target = reinterpret_cast<intptr_t>(lv_anim_get_user_data(anim));
  lv_obj_set_style_translate_y(obj, static_cast<int32_t>(target - 1), LV_PART_MAIN);
  lv_obj_set_style_opa(obj, LV_OPA_COVER, LV_PART_MAIN);
  lv_obj_add_flag(obj, LV_OBJ_FLAG_HIDDEN);
}

inline void overlay_show(lv_obj_t *obj, int32_t target_y, int32_t offset, uint32_t duration, Curve curve) {
  lv_obj_remove_flag(obj, LV_OBJ_FLAG_HIDDEN);
  lv_obj_move_foreground(obj);
  lv_anim_delete(obj, overlay_y_exec);
  lv_anim_delete(obj, overlay_opa_exec);
  lv_obj_set_style_opa(obj, LV_OPA_TRANSP, LV_PART_MAIN);
  lv_obj_set_style_translate_y(obj, target_y + offset, LV_PART_MAIN);

  lv_anim_t y_anim;
  lv_anim_init(&y_anim);
  lv_anim_set_var(&y_anim, obj);
  lv_anim_set_exec_cb(&y_anim, overlay_y_exec);
  lv_anim_set_values(&y_anim, target_y + offset, target_y);
  lv_anim_set_duration(&y_anim, duration);
  set_path(&y_anim, curve);
  lv_anim_start(&y_anim);

  lv_anim_t opa_anim;
  lv_anim_init(&opa_anim);
  lv_anim_set_var(&opa_anim, obj);
  lv_anim_set_exec_cb(&opa_anim, overlay_opa_exec);
  lv_anim_set_values(&opa_anim, LV_OPA_TRANSP, LV_OPA_COVER);
  lv_anim_set_duration(&opa_anim, duration);
  set_path(&opa_anim, curve);
  lv_anim_start(&opa_anim);
}

inline void overlay_hide(lv_obj_t *obj, int32_t target_y, int32_t offset, uint32_t duration, Curve curve) {
  lv_anim_delete(obj, overlay_y_exec);
  lv_anim_delete(obj, overlay_opa_exec);
  const int32_t current_y = lv_obj_get_style_translate_y(obj, LV_PART_MAIN);

  lv_anim_t y_anim;
  lv_anim_init(&y_anim);
  lv_anim_set_var(&y_anim, obj);
  lv_anim_set_exec_cb(&y_anim, overlay_y_exec);
  lv_anim_set_values(&y_anim, current_y, target_y + offset);
  lv_anim_set_duration(&y_anim, duration);
  lv_anim_set_user_data(&y_anim, reinterpret_cast<void *>(static_cast<intptr_t>(target_y + 1)));
  lv_anim_set_completed_cb(&y_anim, overlay_hide_completed);
  set_path(&y_anim, curve);
  lv_anim_start(&y_anim);

  lv_anim_t opa_anim;
  lv_anim_init(&opa_anim);
  lv_anim_set_var(&opa_anim, obj);
  lv_anim_set_exec_cb(&opa_anim, overlay_opa_exec);
  lv_anim_set_values(&opa_anim, lv_obj_get_style_opa(obj, LV_PART_MAIN), LV_OPA_TRANSP);
  lv_anim_set_duration(&opa_anim, duration);
  set_path(&opa_anim, curve);
  lv_anim_start(&opa_anim);
}

inline void dialog_scrim_exec(void *var, int32_t value) {
  lv_obj_set_style_bg_opa(static_cast<lv_obj_t *>(var), static_cast<lv_opa_t>(value), LV_PART_MAIN);
}

inline void dialog_scale_exec(void *var, int32_t value) {
  auto *obj = static_cast<lv_obj_t *>(var);
  lv_obj_set_style_transform_scale_x(obj, value, LV_PART_MAIN);
  lv_obj_set_style_transform_scale_y(obj, value, LV_PART_MAIN);
}

inline void dialog_opa_exec(void *var, int32_t value) {
  lv_obj_set_style_opa(static_cast<lv_obj_t *>(var), static_cast<lv_opa_t>(value), LV_PART_MAIN);
}

inline void dialog_hide_completed(lv_anim_t *anim) {
  auto *root = static_cast<lv_obj_t *>(lv_anim_get_user_data(anim));
  auto *card = lv_obj_get_child(root, 0);
  lv_obj_set_style_bg_opa(root, static_cast<lv_opa_t>(82), LV_PART_MAIN);
  lv_obj_set_style_opa(card, LV_OPA_COVER, LV_PART_MAIN);
  lv_obj_set_style_transform_scale_x(card, 256, LV_PART_MAIN);
  lv_obj_set_style_transform_scale_y(card, 256, LV_PART_MAIN);
  lv_obj_add_flag(root, LV_OBJ_FLAG_HIDDEN);
}

inline void dialog_show(lv_obj_t *root, uint32_t duration, Curve curve) {
  auto *card = lv_obj_get_child(root, 0);
  lv_obj_set_style_transform_pivot_x(card, lv_obj_get_width(card) / 2, LV_PART_MAIN);
  lv_obj_set_style_transform_pivot_y(card, lv_obj_get_height(card) / 2, LV_PART_MAIN);
  lv_obj_remove_flag(root, LV_OBJ_FLAG_HIDDEN);
  lv_obj_move_foreground(root);
  lv_anim_delete(root, dialog_scrim_exec);
  lv_anim_delete(card, dialog_scale_exec);
  lv_anim_delete(card, dialog_opa_exec);
  lv_obj_set_style_bg_opa(root, LV_OPA_TRANSP, LV_PART_MAIN);
  lv_obj_set_style_opa(card, LV_OPA_TRANSP, LV_PART_MAIN);
  lv_obj_set_style_transform_scale_x(card, 205, LV_PART_MAIN);
  lv_obj_set_style_transform_scale_y(card, 205, LV_PART_MAIN);

  lv_anim_t scrim;
  lv_anim_init(&scrim);
  lv_anim_set_var(&scrim, root);
  lv_anim_set_exec_cb(&scrim, dialog_scrim_exec);
  lv_anim_set_values(&scrim, LV_OPA_TRANSP, 82);
  lv_anim_set_duration(&scrim, duration);
  set_path(&scrim, curve);
  lv_anim_start(&scrim);

  lv_anim_t scale;
  lv_anim_init(&scale);
  lv_anim_set_var(&scale, card);
  lv_anim_set_exec_cb(&scale, dialog_scale_exec);
  lv_anim_set_values(&scale, 205, 256);
  lv_anim_set_duration(&scale, duration);
  set_path(&scale, curve);
  lv_anim_start(&scale);

  lv_anim_t opa;
  lv_anim_init(&opa);
  lv_anim_set_var(&opa, card);
  lv_anim_set_exec_cb(&opa, dialog_opa_exec);
  lv_anim_set_values(&opa, LV_OPA_TRANSP, LV_OPA_COVER);
  lv_anim_set_duration(&opa, duration);
  set_path(&opa, curve);
  lv_anim_start(&opa);
}

inline void dialog_hide(lv_obj_t *root, uint32_t duration, Curve curve) {
  auto *card = lv_obj_get_child(root, 0);
  lv_anim_delete(root, dialog_scrim_exec);
  lv_anim_delete(card, dialog_scale_exec);
  lv_anim_delete(card, dialog_opa_exec);

  lv_anim_t scrim;
  lv_anim_init(&scrim);
  lv_anim_set_var(&scrim, root);
  lv_anim_set_exec_cb(&scrim, dialog_scrim_exec);
  lv_anim_set_values(&scrim, lv_obj_get_style_bg_opa(root, LV_PART_MAIN), LV_OPA_TRANSP);
  lv_anim_set_duration(&scrim, duration);
  set_path(&scrim, curve);
  lv_anim_start(&scrim);

  lv_anim_t scale;
  lv_anim_init(&scale);
  lv_anim_set_var(&scale, card);
  lv_anim_set_exec_cb(&scale, dialog_scale_exec);
  lv_anim_set_values(&scale, lv_obj_get_style_transform_scale_x(card, LV_PART_MAIN), 205);
  lv_anim_set_duration(&scale, duration);
  set_path(&scale, curve);
  lv_anim_start(&scale);

  lv_anim_t opa;
  lv_anim_init(&opa);
  lv_anim_set_var(&opa, card);
  lv_anim_set_exec_cb(&opa, dialog_opa_exec);
  lv_anim_set_values(&opa, lv_obj_get_style_opa(card, LV_PART_MAIN), LV_OPA_TRANSP);
  lv_anim_set_duration(&opa, duration);
  lv_anim_set_user_data(&opa, root);
  lv_anim_set_completed_cb(&opa, dialog_hide_completed);
  set_path(&opa, curve);
  lv_anim_start(&opa);
}

inline void label_opa_exec(void *var, int32_t value) {
  lv_obj_set_style_opa(static_cast<lv_obj_t *>(var), static_cast<lv_opa_t>(value), LV_PART_MAIN);
}

inline void label_translate_exec(void *var, int32_t value) {
  lv_obj_set_style_translate_y(static_cast<lv_obj_t *>(var), value, LV_PART_MAIN);
}

inline void label_show(lv_obj_t *label, int32_t offset, uint32_t duration, Curve curve) {
  lv_anim_delete(label, label_opa_exec);
  lv_anim_delete(label, label_translate_exec);
  lv_obj_set_style_opa(label, LV_OPA_TRANSP, LV_PART_MAIN);
  lv_obj_set_style_translate_y(label, offset, LV_PART_MAIN);
  lv_anim_t opa;
  lv_anim_init(&opa);
  lv_anim_set_var(&opa, label);
  lv_anim_set_exec_cb(&opa, label_opa_exec);
  lv_anim_set_values(&opa, LV_OPA_TRANSP, LV_OPA_COVER);
  lv_anim_set_duration(&opa, duration);
  set_path(&opa, curve);
  lv_anim_start(&opa);
  lv_anim_t move;
  lv_anim_init(&move);
  lv_anim_set_var(&move, label);
  lv_anim_set_exec_cb(&move, label_translate_exec);
  lv_anim_set_values(&move, offset, 0);
  lv_anim_set_duration(&move, duration);
  set_path(&move, curve);
  lv_anim_start(&move);
}

inline void label_hide(lv_obj_t *label, int32_t offset, uint32_t duration, Curve curve) {
  lv_anim_delete(label, label_opa_exec);
  lv_anim_delete(label, label_translate_exec);
  lv_anim_t opa;
  lv_anim_init(&opa);
  lv_anim_set_var(&opa, label);
  lv_anim_set_exec_cb(&opa, label_opa_exec);
  lv_anim_set_values(&opa, lv_obj_get_style_opa(label, LV_PART_MAIN), LV_OPA_TRANSP);
  lv_anim_set_duration(&opa, duration);
  set_path(&opa, curve);
  lv_anim_start(&opa);
  lv_anim_t move;
  lv_anim_init(&move);
  lv_anim_set_var(&move, label);
  lv_anim_set_exec_cb(&move, label_translate_exec);
  lv_anim_set_values(&move, lv_obj_get_style_translate_y(label, LV_PART_MAIN), offset);
  lv_anim_set_duration(&move, duration);
  set_path(&move, curve);
  lv_anim_start(&move);
}

#if LV_USE_TEXTAREA
// The textarea owns two labels: the resting label inside the field and the
// floating label on/above the outline. Put both pointers in one context so
// the event callback never depends on the textarea's internal child order.
struct TextFieldLabels {
  lv_obj_t *resting;
  lv_obj_t *floating;
};

inline void text_field_label_update(lv_obj_t *textarea, TextFieldLabels *labels, uint32_t duration, Curve curve) {
  if (labels == nullptr)
    return;
  const char *text = lv_textarea_get_text(textarea);
  const bool active = lv_obj_has_state(textarea, LV_STATE_FOCUSED) || (text != nullptr && text[0] != '\0');
  if (active) {
    if (lv_obj_get_style_opa(labels->resting, LV_PART_MAIN) != LV_OPA_TRANSP) {
      label_hide(labels->resting, -4, duration, curve);
    }
    if (lv_obj_get_style_opa(labels->floating, LV_PART_MAIN) == LV_OPA_TRANSP) {
      label_show(labels->floating, 4, duration, curve);
    }
  } else {
    if (lv_obj_get_style_opa(labels->floating, LV_PART_MAIN) != LV_OPA_TRANSP) {
      label_hide(labels->floating, 4, duration, curve);
    }
    if (lv_obj_get_style_opa(labels->resting, LV_PART_MAIN) == LV_OPA_TRANSP) {
      label_show(labels->resting, -4, duration, curve);
    }
  }
}

#endif  // LV_USE_TEXTAREA

inline void menu_scale_exec(void *var, int32_t value) {
  auto *obj = static_cast<lv_obj_t *>(var);
  lv_obj_set_style_transform_scale_x(obj, value, LV_PART_MAIN);
  lv_obj_set_style_transform_scale_y(obj, value, LV_PART_MAIN);
}

inline void menu_opa_exec(void *var, int32_t value) {
  lv_obj_set_style_opa(static_cast<lv_obj_t *>(var), static_cast<lv_opa_t>(value), LV_PART_MAIN);
}

inline void menu_show(lv_obj_t *list, uint32_t duration, Curve curve) {
  lv_obj_remove_flag(list, LV_OBJ_FLAG_HIDDEN);
  lv_obj_set_style_transform_pivot_x(list, lv_obj_get_width(list) / 2, LV_PART_MAIN);
  lv_obj_set_style_transform_pivot_y(list, lv_obj_get_height(list) / 2, LV_PART_MAIN);
  lv_anim_delete(list, menu_scale_exec);
  lv_anim_delete(list, menu_opa_exec);
  lv_obj_set_style_opa(list, LV_OPA_TRANSP, LV_PART_MAIN);
  lv_obj_set_style_transform_scale_x(list, 230, LV_PART_MAIN);
  lv_obj_set_style_transform_scale_y(list, 230, LV_PART_MAIN);
  lv_anim_t scale;
  lv_anim_init(&scale);
  lv_anim_set_var(&scale, list);
  lv_anim_set_exec_cb(&scale, menu_scale_exec);
  lv_anim_set_values(&scale, 230, 256);
  lv_anim_set_duration(&scale, duration);
  set_path(&scale, curve);
  lv_anim_start(&scale);
  lv_anim_t opa;
  lv_anim_init(&opa);
  lv_anim_set_var(&opa, list);
  lv_anim_set_exec_cb(&opa, menu_opa_exec);
  lv_anim_set_values(&opa, LV_OPA_TRANSP, LV_OPA_COVER);
  lv_anim_set_duration(&opa, duration);
  set_path(&opa, curve);
  lv_anim_start(&opa);
}

inline void menu_hide_completed(lv_anim_t *anim) {
  lv_obj_add_flag(static_cast<lv_obj_t *>(anim->var), LV_OBJ_FLAG_HIDDEN);
}

inline void menu_hide(lv_obj_t *list, uint32_t duration, Curve curve) {
  lv_anim_delete(list, menu_scale_exec);
  lv_anim_delete(list, menu_opa_exec);
  lv_anim_t scale;
  lv_anim_init(&scale);
  lv_anim_set_var(&scale, list);
  lv_anim_set_exec_cb(&scale, menu_scale_exec);
  lv_anim_set_values(&scale, lv_obj_get_style_transform_scale_x(list, LV_PART_MAIN), 230);
  lv_anim_set_duration(&scale, duration);
  set_path(&scale, curve);
  lv_anim_start(&scale);
  lv_anim_t opa;
  lv_anim_init(&opa);
  lv_anim_set_var(&opa, list);
  lv_anim_set_exec_cb(&opa, menu_opa_exec);
  lv_anim_set_values(&opa, lv_obj_get_style_opa(list, LV_PART_MAIN), LV_OPA_TRANSP);
  lv_anim_set_duration(&opa, duration);
  lv_anim_set_completed_cb(&opa, menu_hide_completed);
  set_path(&opa, curve);
  lv_anim_start(&opa);
}

#if LV_USE_TABVIEW
inline void tab_x_exec(void *var, int32_t value) { lv_obj_set_x(static_cast<lv_obj_t *>(var), value); }

inline void tab_indicator_to(lv_obj_t *tabview, lv_obj_t *indicator, uint32_t duration, Curve curve) {
  const uint32_t index = lv_tabview_get_tab_active(tabview);
  auto *button = lv_tabview_get_tab_button(tabview, static_cast<int32_t>(index));
  if (button == nullptr)
    return;
  const int32_t target = lv_obj_get_x(button);
  lv_obj_set_width(indicator, lv_obj_get_width(button));
  lv_obj_set_y(indicator, lv_obj_get_height(lv_obj_get_parent(indicator)) - lv_obj_get_height(indicator));
  lv_obj_scroll_to_view(button, LV_ANIM_ON);
  if (duration == 0) {
    lv_obj_set_x(indicator, target);
    return;
  }
  lv_anim_delete(indicator, tab_x_exec);
  lv_anim_t anim;
  lv_anim_init(&anim);
  lv_anim_set_var(&anim, indicator);
  lv_anim_set_exec_cb(&anim, tab_x_exec);
  lv_anim_set_values(&anim, lv_obj_get_x(indicator), target);
  lv_anim_set_duration(&anim, duration);
  set_path(&anim, curve);
  lv_anim_start(&anim);
}

#endif  // LV_USE_TABVIEW

inline void nav_x_exec(void *var, int32_t value) { lv_obj_set_x(static_cast<lv_obj_t *>(var), value); }

inline void nav_y_exec(void *var, int32_t value) { lv_obj_set_y(static_cast<lv_obj_t *>(var), value); }

inline void nav_indicator_to(lv_obj_t *indicator, lv_obj_t *button, uint32_t duration, Curve curve) {
  lv_obj_remove_flag(indicator, LV_OBJ_FLAG_HIDDEN);
  const int32_t target_x = lv_obj_get_x(button);
  const int32_t target_y = lv_obj_get_y(button) + 2;
  lv_anim_delete(indicator, nav_x_exec);
  lv_anim_delete(indicator, nav_y_exec);
  if (duration == 0) {
    lv_obj_set_x(indicator, target_x);
    lv_obj_set_y(indicator, target_y);
    return;
  }
  lv_anim_t x_anim;
  lv_anim_init(&x_anim);
  lv_anim_set_var(&x_anim, indicator);
  lv_anim_set_exec_cb(&x_anim, nav_x_exec);
  lv_anim_set_values(&x_anim, lv_obj_get_x(indicator), target_x);
  lv_anim_set_duration(&x_anim, duration);
  set_path(&x_anim, curve);
  lv_anim_start(&x_anim);
  lv_anim_t y_anim;
  lv_anim_init(&y_anim);
  lv_anim_set_var(&y_anim, indicator);
  lv_anim_set_exec_cb(&y_anim, nav_y_exec);
  lv_anim_set_values(&y_anim, lv_obj_get_y(indicator), target_y);
  lv_anim_set_duration(&y_anim, duration);
  set_path(&y_anim, curve);
  lv_anim_start(&y_anim);
}

}  // namespace motion
}  // namespace esphome::material_design3
