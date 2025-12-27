/**
 * @file alert_task.h
 * @brief Drowsiness alert task for LED and buzzer control
 */

#ifndef ALERT_TASK_H
#define ALERT_TASK_H

/**
 * @brief Start drowsiness alert task
 * 
 * Creates a FreeRTOS task that controls LED and buzzer based on alert state.
 * When drowsy: Red LED + buzzer alert pattern
 * When awake:  Green LED + buzzer off
 */
void alert_task_start(void);

#endif // ALERT_TASK_H


