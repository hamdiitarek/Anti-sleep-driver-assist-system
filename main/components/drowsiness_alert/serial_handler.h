/**
 * @file serial_handler.h
 * @brief Serial command handler for ESP32 Drowsiness Alert System
 */

#ifndef SERIAL_HANDLER_H
#define SERIAL_HANDLER_H

#include <stdbool.h>

/**
 * @brief System alert state
 * 
 * This variable is shared between serial handler and alert task.
 * Set to true when DROWSY command is received, false for AWAKE.
 */
extern volatile bool drowsy_alert_active;

/**
 * @brief Start serial command handler task
 * 
 * Creates a FreeRTOS task that reads commands from USB console.
 * Supported commands:
 *   - DROWSY: Activate alert (red LED + buzzer)
 *   - AWAKE:  Deactivate alert (green LED, buzzer off)
 *   - START:  System initialization acknowledgment
 */
void serial_handler_start(void);

#endif // SERIAL_HANDLER_H


