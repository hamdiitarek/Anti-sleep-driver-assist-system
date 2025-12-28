/**
 * @file drowsiness_alert_main.c
 * @brief Main application entry point for ESP32 Drowsiness Alert System
 * 
 * This file orchestrates all components and initializes the system.
 */

#include <stdio.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "led_control.h"
#include "buzzer.h"
#include "serial_handler.h"
#include "alert_task.h"
#include "config.h"

static const char *TAG = "main";

/**
 * @brief Main application entry point
 * 
 * Initializes hardware and starts FreeRTOS tasks.
 */
void app_main(void)
{
    ESP_LOGI(TAG, "Starting ESP32 Drowsiness Alert System");
    
    // ========================================================================
    // Hardware Initialization
    // ========================================================================
    
    // Initialize buzzer
    buzzer_init();
    
    // Initialize LED control
    led_control_init();
    
    // ========================================================================
    // System Information
    // ========================================================================
    
    ESP_LOGI(TAG, "Hardware initialized:");
    ESP_LOGI(TAG, "  - Buzzer on GPIO %d", BUZZER_PIN);
    ESP_LOGI(TAG, "  - RGB LED on GPIO %d", RGB_LED_PIN);
    ESP_LOGI(TAG, "  - Serial: USB console at 115200 baud");
    
    // Initial LED state (green = ready)
    led_set_color(0, 255, 0);
    
    // Send startup message
    printf("\r\n\r\n========================================\r\n");
    printf("ESP32 Drowsiness Alert System\r\n");
    printf("========================================\r\n");
    printf("System Ready - Waiting for commands\r\n");
    printf("Commands: DROWSY, AWAKE, START\r\n");
    printf("========================================\r\n\r\n");
    
    // ========================================================================
    // Create FreeRTOS Tasks
    // ========================================================================
    
    // Start serial handler first (higher priority)
    serial_handler_start();
    
    // Small delay to ensure serial handler is ready
    vTaskDelay(pdMS_TO_TICKS(100));
    
    // Start alert task
    alert_task_start();
    
    ESP_LOGI(TAG, "System running - Ready to receive commands");
}
