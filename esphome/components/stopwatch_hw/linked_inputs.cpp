// ESPHome 2026.12.2 APIConnection adapter (GPL-3.0), based on api/api_wizard.cpp.
// StopWatch uses dynamic entity IDs without a wizard. A configured wizard
// already provides the implementation, so never define the method twice.
#include "esphome/core/defines.h"
#if defined(USE_API_WIZARD_LINKED_INPUTS) && !defined(USE_API_WIZARD)
#include "esphome/components/api/api_server.h"
namespace esphome::api {
void APIConnection::resend_state_subscriptions(const char *entity_id) {
  if (!this->flags_.home_assistant_states)
    return;
  const APIServer::HomeAssistantStateSubscription *it;
  for (size_t i = 0; (it = this->parent_->get_state_sub(i)) != nullptr; i++) {
    if (it->entity_id != entity_id)
      continue;
    if (!this->send_state_subscription_(it->entity_id, it->attribute, it->once)) {
      // Could not send now: send every subscription again from the loop
      this->state_subs_at_ = 0;
      return;
    }
  }
}
}
#endif
