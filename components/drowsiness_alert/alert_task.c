/**
 * @file alert_task.c
 * @brief Drowsiness alert task implementation
 */

#include "alert_task.h"
#include "serial_handler.h"
#include "led_control.h"
#include "buzzer.h"
#include "config.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"

static const char *TAG = "alert_task";

/**
 * Drowsiness alert task - controls LED and buzzer based on alert state
 */
static void drowsy_alert_task(void *arg)
{
    ESP_LOGI(TAG, "Drowsy alert task started");
    
    while (1) {
        if (drowsy_alert_active) {
            // Flash LED red and play VW alert pattern
            led_set_color(255, 0, 0);  // Red LED
            buzzer_play_alert();
            // No additional delay needed - buzzer_play_alert has built-in timing
        } else {
            // Turn off LED and buzzer when not drowsy
            led_set_color(0, 255, 0);  // Green LED (awake status)
            buzzer_off();
            vTaskDelay(pdMS_TO_TICKS(ALERT_TASK_DELAY_MS));
        }
    }
}

void alert_task_start(void)
{
    xTaskCreate(
        drowsy_alert_task,
        "drowsy_alert",
        ALERT_TASK_STACK_SIZE,
        NULL,
        ALERT_TASK_PRIORITY,
        NULL
    );
    
    ESP_LOGI(TAG, "Alert task created");
}


