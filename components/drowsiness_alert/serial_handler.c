/**
 * @file serial_handler.c
 * @brief Serial command handler implementation
 */

#include "serial_handler.h"
#include "config.h"
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"

static const char *TAG = "serial_handler";

// System state - shared with alert task
volatile bool drowsy_alert_active = false;

/**
 * Serial command task - reads commands from USB console
 * This matches the original working implementation exactly
 */
static void serial_command_task(void *arg)
{
    char command_buffer[COMMAND_BUFFER_SIZE];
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

void serial_handler_start(void)
{
    // Ensure stdin is line-buffered for proper command reading
    setvbuf(stdin, NULL, _IONBF, 0);
    
    xTaskCreate(
        serial_command_task,
        "serial_cmd",
        SERIAL_TASK_STACK_SIZE,
        NULL,
        SERIAL_TASK_PRIORITY,
        NULL
    );
    
    ESP_LOGI(TAG, "Serial handler task created");
}


