/**
 * @file buzzer.c
 * @brief Active buzzer control implementation
 */

#include "buzzer.h"
#include "config.h"
#include "driver/gpio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_err.h"

static const char *TAG = "buzzer";

void buzzer_init(void)
{
    ESP_LOGI(TAG, "Initializing buzzer on GPIO %d", BUZZER_PIN);
    
    // Configure GPIO for buzzer
    gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << BUZZER_PIN),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));
    gpio_set_level(BUZZER_PIN, 1);  // Start with buzzer OFF
    
    ESP_LOGI(TAG, "Buzzer initialized");
}

void buzzer_play_alert(void)
{
    // First beep
    gpio_set_level(BUZZER_PIN, 0);  // Buzzer ON
    vTaskDelay(pdMS_TO_TICKS(BUZZER_BEEP_DURATION_MS));
    gpio_set_level(BUZZER_PIN, 1);  // Buzzer OFF
    
    // Pause between beeps
    vTaskDelay(pdMS_TO_TICKS(BUZZER_PAUSE_BETWEEN_BEEPS_MS));
    
    // Second beep
    gpio_set_level(BUZZER_PIN, 0);  // Buzzer ON
    vTaskDelay(pdMS_TO_TICKS(BUZZER_BEEP_DURATION_MS));
    gpio_set_level(BUZZER_PIN, 1);  // Buzzer OFF
    
    // Longer pause before repeating pattern
    vTaskDelay(pdMS_TO_TICKS(BUZZER_PAUSE_BETWEEN_CYCLES_MS));
}

void buzzer_off(void)
{
    gpio_set_level(BUZZER_PIN, 1);  // Buzzer OFF
}

void buzzer_deinit(void)
{
    buzzer_off();
    ESP_LOGI(TAG, "Buzzer deinitialized");
}


