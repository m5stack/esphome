set(WATCH_ROOT "@WATCH@")
set(WATCH_ASSETS "${PROJECT_DIR}/stopwatch")
file(GLOB_RECURSE WATCH_SOURCES "${WATCH_ROOT}/*.cpp" "${WATCH_ROOT}/*.cc" "${WATCH_ROOT}/*.c")
target_sources(${COMPONENT_LIB} PRIVATE ${WATCH_SOURCES})
target_include_directories(${COMPONENT_LIB} PRIVATE "${WATCH_ROOT}" "${WATCH_ASSETS}"
    "${WATCH_ROOT}/apps/common/arc_top_clock" "${WATCH_ROOT}/apps/common/status_bar")
target_compile_definitions(${COMPONENT_LIB} PRIVATE
    USE_API_WIZARD_LINKED_INPUTS USE_API_HOMEASSISTANT_ACTION_RESPONSES HAVE_WEAK_SYMBOLS=1 HAVE_INLINE_ASM=1)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wno-error -Wno-unused-variable -Wno-unused-function)
target_add_binary_data(${COMPONENT_LIB} "${WATCH_ASSETS}/dashboard.bin" BINARY)
target_add_binary_data(${COMPONENT_LIB} "${WATCH_ASSETS}/boot_sfx.bin" BINARY)

# IDF 6 no longer re-exports peripheral drivers from the umbrella driver component.
# M5GFX 0.2.24 uses these directly in its ESP32 platform sources.
if(IDF_VERSION_MAJOR GREATER_EQUAL 6)
    idf_component_get_property(watch_gfx_lib M5GFX COMPONENT_LIB)
    target_link_libraries(${watch_gfx_lib} PRIVATE idf::esp_driver_ledc idf::esp_driver_i2s)
endif()
