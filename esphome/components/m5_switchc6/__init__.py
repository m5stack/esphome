import esphome.codegen as cg

DEPENDENCIES = ["espnow"]
CODEOWNERS = ["@jason"]
DOMAIN = "m5_switchc6"

m5_switchc6_ns = cg.esphome_ns.namespace("m5_switchc6")

# 常量定义
CONF_ESPNOW_ID = "espnow_id"
CONF_RESPONSE_TOKEN = "response_token"
CONF_RETRY_COUNT = "retry_count"
CONF_RETRY_INTERVAL = "retry_interval"
