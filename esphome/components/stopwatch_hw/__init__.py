"""Hardware and media integration for the M5Stack StopWatch."""
from pathlib import Path
import esphome.config_validation as cv
from esphome.components import esp32, font, i2c
from esphome import pins
import json
from esphome.core import CORE
from esphome.types import ConfigType
from . import artwork

DOMAIN = "stopwatch_hw"
EXPANDER_PINS = ("motor_enable", "l3b_enable", "speaker_pa", "touch_reset",
                 "display_reset", "mux_control", "audio_enable")
PWM_OUTPUTS = (9, 8, 11, 10)  # Fixed M5IOE1 channel routing.
ROOT = Path(__file__).parent
DEPENDENCIES = ['esp32','i2c','lvgl','api','psram','voice_assistant','wifi']
def fixed(n, validate):
    return cv.All(cv.ensure_list(validate), cv.Length(min=n, max=n))


def _validate_outputs(config: ConfigType) -> ConfigType:
    pmic = config["pmic"]
    if pmic["charge_status_pin"] == pmic["charge_program_pin"]:
        raise cv.Invalid("M5PM1 charge status and program pins must differ", path=["pmic"])
    pins_by_role = config["expander_pins"]
    if len(set(pins_by_role.values())) != len(pins_by_role):
        raise cv.Invalid("Each M5IOE1 output needs a distinct pin", path=["expander_pins"])
    if pins_by_role["motor_enable"] != PWM_OUTPUTS[config["motor_pwm_channel"]]:
        raise cv.Invalid("M5IOE1 PWM channels 0-3 drive IO9, IO8, IO11 and IO10 respectively",
                         path=["motor_pwm_channel"])
    return config


CONFIG_SCHEMA = cv.All(cv.Schema({
    cv.Required('i2c_id'): cv.use_id(i2c.I2CBus),
    cv.Required('expander_addresses'): fixed(2, cv.i2c_address),
    cv.Required("pmic"): cv.Schema({
        cv.Required("model"): cv.one_of("M5PM1"),
        cv.Required("address"): cv.i2c_address,
        cv.Required("charge_status_pin"): cv.int_range(min=0, max=4),
        cv.Required("charge_program_pin"): cv.int_range(min=0, max=4),
    }),
    cv.Required("expander_frequency"): cv.All(cv.frequency, cv.one_of(100000, 400000)),
    cv.Required("expander_pins"): cv.Schema({
        cv.Required(key): cv.int_range(min=1, max=14) for key in EXPANDER_PINS
    }),
    cv.Required("motor_pwm_channel"): cv.int_range(min=0, max=3),
    cv.Required("motor_pwm_frequency"): cv.All(cv.frequency, cv.Range(min=1000, max=10000)),
    cv.Required("audio_codec"): cv.Schema({
        cv.Required("model"): cv.one_of("ES8311"),
        cv.Required("address"): cv.All(cv.i2c_address, cv.one_of(0x18, 0x19)),
    }),
    cv.Required('rtc_address'): cv.i2c_address,
    cv.Required('imu_address'): cv.i2c_address,
    cv.Required('i2s'): cv.Schema({
        cv.Required(k+'_pin'): pins.internal_gpio_output_pin_number if k != 'din' else pins.internal_gpio_input_pin_number
        for k in ('mclk','bclk','lrclk','din','dout')}).extend({
            cv.Required('port'): cv.int_range(min=0, max=1),
        }),
    cv.Required('guide_duration'): cv.positive_time_period_milliseconds,
    cv.Required('camera_frame_interval'): cv.positive_time_period_milliseconds,
    cv.Required('camera_stale_timeout'): cv.positive_time_period_milliseconds,
    cv.Required('menu_labels'): fixed(9, cv.string_strict),
    cv.Required('settings_labels'): fixed(6, cv.string_strict),
    cv.Required('mode_labels'): fixed(4, cv.string_strict),
    cv.Required('mode_colors'): fixed(4, cv.hex_int_range(min=0,max=0xffffff)),
    cv.Required('progress_colors'): fixed(2, cv.hex_int_range(min=0,max=0xffffff)),
    cv.Required('status_colors'): fixed(2, cv.hex_int_range(min=0,max=0xffffff)),
    cv.Required('accent_colors'): fixed(7, cv.hex_int_range(min=0,max=0xffffff)),
    cv.Required('fonts'): artwork.FONT_SCHEMA,
    cv.Required('image_url'): cv.url,
    cv.Required('sound_url'): cv.url,
    cv.Required('ui_font'): font.font_file_schema,
    cv.Required('fallback_font'): font.font_file_schema,
    cv.Optional('chinese_glyphs',default=True): cv.boolean,
}), _validate_outputs)


async def to_code(config):
    from . import libraries
    out = Path(CORE.relative_build_path('stopwatch'))
    esp32.request_tls()
    for name in ('driver','esp_driver_i2c','esp_driver_i2s','esp_driver_ledc','esp_http_client',
                 'esp_http_server','esp_lcd','wear_levelling','fatfs','sdmmc','esp_adc','esp_driver_sdmmc','json','esp_phy','tcp_transport'):
        esp32.include_builtin_idf_component(name)
    libraries.register()
    artwork.generate(config,out)
    bus = next(item for item in CORE.config['i2c'] if item['id'] == config['i2c_id'])
    values = {'i2c_sda':bus['sda'], 'i2c_scl':bus['scl'], 'i2c_frequency':bus['frequency'],
              'outputs_primary_address':config['expander_addresses'][0],
              'outputs_secondary_address':config['expander_addresses'][1],
              'rtc_address':config['rtc_address'], 'imu_address':config['imu_address']}
    for key in ('guide_duration','camera_frame_interval','camera_stale_timeout'):
        values[key] = config[key].total_milliseconds
    for key in ("address", "charge_status_pin", "charge_program_pin"):
        values["pmic_" + key] = config["pmic"][key]
    values.update({"io_" + key: value for key, value in config["expander_pins"].items()})
    for key in ("expander_frequency", "motor_pwm_channel", "motor_pwm_frequency"):
        values[key] = config[key]
    values["codec_address"] = config["audio_codec"]["address"]
    values["i2s_port"] = config["i2s"]["port"]
    for key, pin in config['i2s'].items():
        if key == "port":
            continue
        name = {'din_pin':'data_in','dout_pin':'data_out'}.get(key,key[:-4])
        values['i2s_'+name] = pin
    constants(out, 'watch_hardware', values, config)
    esp32.add_src_cmake((ROOT/'watch.cmake').read_text('utf8').replace('@WATCH@',(ROOT/'watch').as_posix()))


def constants(out, name, values, config=None):
    out.mkdir(exist_ok=True,parents=True)
    lines = ['#pragma once', 'namespace watch_config {']
    for key, value in values.items():
        lines.append(f'inline constexpr int {key} = {int(value)};')
    if config:
        for key in ('menu_labels', 'settings_labels', 'mode_labels', 'mode_colors',
                    'accent_colors', 'status_colors', 'progress_colors'):
            typ = 'const char *' if key.endswith('_labels') else 'unsigned'
            items = ', '.join(json.dumps(v) for v in config[key])
            lines.append(f'inline constexpr {typ} {key}[] = {{{items}}};')
    (out / (name+'.h')).write_text('\n'.join(lines+['}', '']),encoding='utf8')
