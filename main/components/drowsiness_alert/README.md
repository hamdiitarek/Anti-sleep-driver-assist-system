# Drowsiness Alert Component

ESP32 component for drowsiness alert system with LED and buzzer control.

## Structure

```
drowsiness_alert/
├── config.h              # Configuration constants
├── led_control.h/c       # WS2812 RGB LED control via RMT
├── buzzer.h/c            # Active buzzer control
├── serial_handler.h/c    # Serial command processing
├── alert_task.h/c        # Alert task implementation
├── CMakeLists.txt        # Component build configuration
└── idf_component.yml     # Component manifest
```

## Modules

### config.h
Centralized configuration constants:
- GPIO pin definitions
- Timing constants
- Task configuration
- Buffer sizes

### led_control
WS2812 RGB LED control using RMT peripheral:
- `led_control_init()` - Initialize RMT for LED
- `led_set_color()` - Set LED color (RGB)
- `led_control_deinit()` - Cleanup resources

### buzzer
Active buzzer control:
- `buzzer_init()` - Initialize GPIO for buzzer
- `buzzer_play_alert()` - Play VW-style beep-beep pattern
- `buzzer_off()` - Turn buzzer off
- `buzzer_deinit()` - Cleanup resources

### serial_handler
Serial command handler:
- Reads commands from USB console
- Processes DROWSY, AWAKE, START commands
- Updates shared `drowsy_alert_active` state
- `serial_handler_start()` - Start command handler task

### alert_task
Alert task implementation:
- Monitors `drowsy_alert_active` state
- Controls LED and buzzer based on state
- `alert_task_start()` - Start alert task

## Usage

The component is automatically included when the main component requires it:

```cmake
REQUIRES drowsiness_alert
```

All headers are in the component's include directory, so you can include them directly:

```c
#include "led_control.h"
#include "buzzer.h"
#include "serial_handler.h"
#include "alert_task.h"
#include "config.h"
```


