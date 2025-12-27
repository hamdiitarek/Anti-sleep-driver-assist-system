/**
 * @file led_control.c
 * @brief WS2812 RGB LED control implementation
 */

#include "led_control.h"
#include "config.h"
#include "driver/rmt_tx.h"
#include "esp_log.h"
#include "esp_err.h"

static const char *TAG = "led_control";

static rmt_channel_handle_t rmt_channel = NULL;
static rmt_encoder_handle_t rmt_encoder = NULL;
static rmt_transmit_config_t tx_config;

// WS2812 LED data buffer
rmt_symbol_word_t led_data[BITS_PER_LED];

void led_control_init(void)
{
    ESP_LOGI(TAG, "Initializing RMT for RGB LED");

    // Configure RMT channel
    rmt_tx_channel_config_t channel_config = {
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = RMT_RESOLUTION_HZ,
        .mem_block_symbols = RMT_MEM_BLOCK_SYMBOLS,
        .trans_queue_depth = RMT_TRANS_QUEUE_DEPTH,
        .gpio_num = RGB_LED_PIN,
    };
    ESP_ERROR_CHECK(rmt_new_tx_channel(&channel_config, &rmt_channel));

    // Create a copy encoder for transmitting raw RMT symbols
    rmt_copy_encoder_config_t copy_encoder_config = {};
    ESP_ERROR_CHECK(rmt_new_copy_encoder(&copy_encoder_config, &rmt_encoder));

    // Configure transmit settings
    tx_config.loop_count = 0;

    // Enable the RMT channel
    ESP_ERROR_CHECK(rmt_enable(rmt_channel));
    
    ESP_LOGI(TAG, "LED control initialized");
}

void led_set_color(uint8_t red, uint8_t green, uint8_t blue)
{
    if (rmt_channel == NULL) {
        ESP_LOGE(TAG, "LED control not initialized");
        return;
    }

    // WS2812 uses GRB format (Green-Red-Blue)
    uint32_t grb = (green << 16) | (red << 8) | blue;
    
    // Encode each bit into RMT symbols
    for (int i = 0; i < BITS_PER_LED; i++) {
        if (grb & (1 << (23 - i))) {
            // Bit 1: High for 0.8us, Low for 0.4us
            led_data[i].level0 = 1;
            led_data[i].duration0 = WS2812_BIT_1_HIGH_TICKS;
            led_data[i].level1 = 0;
            led_data[i].duration1 = WS2812_BIT_1_LOW_TICKS;
        } else {
            // Bit 0: High for 0.4us, Low for 0.8us
            led_data[i].level0 = 1;
            led_data[i].duration0 = WS2812_BIT_0_HIGH_TICKS;
            led_data[i].level1 = 0;
            led_data[i].duration1 = WS2812_BIT_0_LOW_TICKS;
        }
    }
    
    // Transmit the data to the LED
    ESP_ERROR_CHECK(rmt_transmit(rmt_channel, rmt_encoder, led_data, sizeof(led_data), &tx_config));
    ESP_ERROR_CHECK(rmt_tx_wait_all_done(rmt_channel, -1));
}

void led_control_deinit(void)
{
    if (rmt_channel != NULL) {
        rmt_disable(rmt_channel);
        rmt_del_channel(rmt_channel);
        rmt_del_encoder(rmt_encoder);
        rmt_channel = NULL;
        rmt_encoder = NULL;
        ESP_LOGI(TAG, "LED control deinitialized");
    }
}


