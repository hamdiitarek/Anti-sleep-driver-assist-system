/**
 * @file config.h
 * @brief Configuration constants for ESP32 Drowsiness Alert System
 */

#ifndef CONFIG_H
#define CONFIG_H

// GPIO Pin Definitions
#define BUZZER_PIN 4
#define RGB_LED_PIN 48

// WS2812 LED Configuration
#define BITS_PER_LED 24  // 24 bits per LED (8 bits per color: GRB format)

// Buzzer Alert Timing Constants (milliseconds)
#define BUZZER_BEEP_DURATION_MS 200      // Duration of each beep
#define BUZZER_PAUSE_BETWEEN_BEEPS_MS 150  // Pause between beeps
#define BUZZER_PAUSE_BETWEEN_CYCLES_MS 300  // Pause before repeating pattern

// RMT Configuration
#define RMT_RESOLUTION_HZ (10 * 1000 * 1000)  // 10MHz = 100ns per tick
#define RMT_MEM_BLOCK_SYMBOLS 64
#define RMT_TRANS_QUEUE_DEPTH 4

// WS2812 Timing (in RMT ticks at 10MHz = 100ns per tick)
#define WS2812_BIT_1_HIGH_TICKS 8   // 0.8us for bit 1 high
#define WS2812_BIT_1_LOW_TICKS 4    // 0.4us for bit 1 low
#define WS2812_BIT_0_HIGH_TICKS 4   // 0.4us for bit 0 high
#define WS2812_BIT_0_LOW_TICKS 8    // 0.8us for bit 0 low

// Task Configuration
#define SERIAL_TASK_STACK_SIZE 4096
#define SERIAL_TASK_PRIORITY 10
#define ALERT_TASK_STACK_SIZE 4096
#define ALERT_TASK_PRIORITY 5
#define SERIAL_TASK_DELAY_MS 10
#define ALERT_TASK_DELAY_MS 100

// Serial Command Buffer
#define COMMAND_BUFFER_SIZE 32

#endif // CONFIG_H


