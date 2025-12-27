/**
 * @file led_control.h
 * @brief WS2812 RGB LED control using RMT peripheral
 */

#ifndef LED_CONTROL_H
#define LED_CONTROL_H

#include <stdint.h>

/**
 * @brief Initialize RMT peripheral for WS2812 RGB LED control
 * 
 * RMT is used to generate precise timing signals required by WS2812 LEDs.
 * This function must be called before using any LED functions.
 */
void led_control_init(void);

/**
 * @brief Set RGB LED color
 * 
 * @param red Red component (0-255)
 * @param green Green component (0-255)
 * @param blue Blue component (0-255)
 * 
 * @note WS2812 uses GRB format (not RGB)
 */
void led_set_color(uint8_t red, uint8_t green, uint8_t blue);

/**
 * @brief Cleanup LED control resources
 */
void led_control_deinit(void);

#endif // LED_CONTROL_H

