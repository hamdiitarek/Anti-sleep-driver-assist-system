// Active Buzzer with RGB LED - Serial Control
// Buzzer at GPIO 4, RGB LED at GPIO 48
// Serial: Uses USB console (stdin/stdout)

#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "driver/rmt_tx.h"
#include "esp_log.h"

static const char *TAG = "drowsiness_alert";

#define BUZZER_PIN 4
#define RGB_LED_PIN 48

static rmt_channel_handle_t rmt_channel = NULL;
static rmt_encoder_handle_t rmt_encoder = NULL;
static rmt_transmit_config_t tx_config;

// System state
volatile bool drowsy_alert_active = false;

// WS2812 requires 24 bits per LED (8 bits per color: GRB format)
#define BITS_PER_LED 24
rmt_symbol_word_t led_data[BITS_PER_LED];

static void setup_rmt(void)
{
    ESP_LOGI(TAG, "Initializing RMT for RGB LED");

    // Configure RMT channel
    rmt_tx_channel_config_t channel_config = {
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = 10 * 1000 * 1000,  // 10MHz resolution = 100ns per tick
        .mem_block_symbols = 64,
        .trans_queue_depth = 4,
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
}

static void set_led_color(uint8_t red, uint8_t green, uint8_t blue)
{
    // WS2812 uses GRB format
    uint32_t grb = (green << 16) | (red << 8) | blue;
    
    // Encode each bit
    for (int i = 0; i < BITS_PER_LED; i++) {
        if (grb & (1 << (23 - i))) {
            // Bit 1: High for 0.8us, Low for 0.4us
            led_data[i].level0 = 1;
            led_data[i].duration0 = 8;  // 800ns
            led_data[i].level1 = 0;
            led_data[i].duration1 = 4;  // 400ns
        } else {
            // Bit 0: High for 0.4us, Low for 0.8us
            led_data[i].level0 = 1;
            led_data[i].duration0 = 4;  // 400ns
            led_data[i].level1 = 0;
            led_data[i].duration1 = 8;  // 800ns
        }
    }
    
    // Transmit the data
    ESP_ERROR_CHECK(rmt_transmit(rmt_channel, rmt_encoder, led_data, sizeof(led_data), &tx_config));
    ESP_ERROR_CHECK(rmt_tx_wait_all_done(rmt_channel, -1));
}

// VW Alert Pattern for Active Buzzer (simple beep-beep pattern)
static void play_vw_alert(void)
{
    // First beep - short
    gpio_set_level(BUZZER_PIN, 0);  // Buzzer ON
    vTaskDelay(pdMS_TO_TICKS(200));  // 200ms beep
    gpio_set_level(BUZZER_PIN, 1);  // Buzzer OFF
    
    // Pause between beeps
    vTaskDelay(pdMS_TO_TICKS(150));  // 150ms silence
    
    // Second beep - short
    gpio_set_level(BUZZER_PIN, 0);  // Buzzer ON
    vTaskDelay(pdMS_TO_TICKS(200));  // 200ms beep
    gpio_set_level(BUZZER_PIN, 1);  // Buzzer OFF
    
    // Longer pause before repeating
    vTaskDelay(pdMS_TO_TICKS(300));  // 300ms silence
}

// Task to handle serial commands (reading from USB console)
static void serial_command_task(void *arg)
{
    char command_buffer[32];
    int cmd_index = 0;
    
    ESP_LOGI(TAG, "Serial command task started");
    
    while (1) {
        int c = fgetc(stdin);
        
        if (c != EOF) {
            // Check for line ending
            if (c == '\r' || c == '\n') {
                if (cmd_index > 0) {
                    command_buffer[cmd_index] = '\0';
                    
                    ESP_LOGI(TAG, "Received command: %s", command_buffer);
                    
                    // Process command
                    if (strcmp(command_buffer, "DROWSY") == 0) {
                        ESP_LOGI(TAG, "DROWSY ALERT ACTIVATED!");
                        drowsy_alert_active = true;
                        printf("\r\n!!! DROWSINESS DETECTED !!!\r\n");
                        printf("Activating LED and buzzer...\r\n");
                    }
                    else if (strcmp(command_buffer, "AWAKE") == 0) {
                        ESP_LOGI(TAG, "Driver is AWAKE");
                        drowsy_alert_active = false;
                        printf("[OK] Driver is awake - Alert OFF\r\n");
                    }
                    else if (strcmp(command_buffer, "START") == 0) {
                        ESP_LOGI(TAG, "System START command received");
                        printf("\r\n=== ESP32 Drowsiness Alert System Ready ===\r\n");
                        printf("Waiting for DROWSY/AWAKE commands...\r\n");
                    }
                    
                    cmd_index = 0;
                }
            }
            // Build command
            else if (cmd_index < sizeof(command_buffer) - 1) {
                command_buffer[cmd_index++] = (char)c;
            }
        }
        
        vTaskDelay(pdMS_TO_TICKS(10));
    }
}

// Task to handle drowsiness alert (LED + Buzzer)
static void drowsy_alert_task(void *arg)
{
    ESP_LOGI(TAG, "Drowsy alert task started");
    
    while (1) {
        if (drowsy_alert_active) {
            // Flash LED red and play VW alert pattern
            set_led_color(255, 0, 0);  // Red LED
            play_vw_alert();
            // No additional delay needed - play_vw_alert has built-in timing
        } else {
            // Turn off LED and buzzer when not drowsy
            set_led_color(0, 255, 0);  // Green LED (awake status)
            gpio_set_level(BUZZER_PIN, 1);  // Buzzer OFF
            vTaskDelay(pdMS_TO_TICKS(100));
        }
    }
}

void app_main(void)
{
    ESP_LOGI(TAG, "Starting ESP32 Drowsiness Alert System");
    
    // Configure GPIO for buzzer
    gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << BUZZER_PIN),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    gpio_config(&io_conf);
    gpio_set_level(BUZZER_PIN, 1);  // Start with buzzer OFF
    
    // Setup RMT for RGB LED
    setup_rmt();
    
    ESP_LOGI(TAG, "Hardware initialized:");
    ESP_LOGI(TAG, "  - Buzzer on GPIO %d", BUZZER_PIN);
    ESP_LOGI(TAG, "  - RGB LED on GPIO %d", RGB_LED_PIN);
    ESP_LOGI(TAG, "  - Serial: USB console at 115200 baud");
    
    // Initial LED state (green = ready)
    set_led_color(0, 255, 0);
    
    // Send startup message
    printf("\r\n\r\n========================================\r\n");
    printf("ESP32 Drowsiness Alert System\r\n");
    printf("========================================\r\n");
    printf("System Ready - Waiting for commands\r\n");
    printf("Commands: DROWSY, AWAKE, START\r\n");
    printf("========================================\r\n\r\n");
    
    // Create FreeRTOS tasks
    xTaskCreate(serial_command_task, "serial_cmd", 4096, NULL, 10, NULL);
    xTaskCreate(drowsy_alert_task, "drowsy_alert", 4096, NULL, 5, NULL);
    
    ESP_LOGI(TAG, "System running - Ready to receive commands");
}
