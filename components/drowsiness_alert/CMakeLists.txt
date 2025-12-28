idf_component_register(
    SRCS 
        "led_control.c"
        "buzzer.c"
        "serial_handler.c"
        "alert_task.c"
    INCLUDE_DIRS 
        "."
    REQUIRES 
        driver
        esp_driver_uart
)


