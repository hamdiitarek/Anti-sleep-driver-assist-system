/**
 * @file buzzer.h
 * @brief Active buzzer control functions
 */

#ifndef BUZZER_H
#define BUZZER_H

/**
 * @brief Initialize buzzer GPIO
 * 
 * Configures the buzzer pin as output and sets it to OFF state.
 */
void buzzer_init(void);

/**
 * @brief Play VW-style alert pattern (beep-beep)
 * 
 * Pattern: Beep (200ms) -> Pause (150ms) -> Beep (200ms) -> Long pause (300ms)
 * 
 * @note Active buzzer is LOW-active (0 = ON, 1 = OFF)
 * @note This function blocks until the pattern completes
 */
void buzzer_play_alert(void);

/**
 * @brief Turn buzzer off
 */
void buzzer_off(void);

/**
 * @brief Cleanup buzzer resources
 */
void buzzer_deinit(void);

#endif // BUZZER_H


