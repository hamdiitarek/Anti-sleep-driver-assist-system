# Anti-Sleep Driver Assist System

A real-time drowsiness detection system using computer vision and ESP32 hardware integration.

## Project Structure

```
Anti-sleep-driver-assist-system/
├── drowsiness_detector/          # Main Python package
│   ├── __init__.py              # Package initialization
│   ├── config.py                # Configuration class
│   ├── serial_communicator.py   # ESP32 serial communication
│   ├── frame_processor.py      # Face/eye detection and preprocessing
│   ├── detector.py              # ML model inference and state tracking
│   └── alert_manager.py         # Visual, audio, and serial alerts
│
├── scripts/                      # Executable scripts
│   ├── camera_detection.py      # Main detection script
│   └── test_drowsy_serial.py    # ESP32 test script
│
├── models/                      # Machine learning models
│   └── eye_model_int8.tflite   # TensorFlow Lite eye classification model
│
├── data/                        # Data files
│   ├── haarcascade_eye.xml     # Eye detection cascade
│   └── haarcascade_frontalface_default.xml  # Face detection cascade
│
├── main/                        # ESP32 firmware (ESP-IDF standard name)
│   ├── drowsiness_alert_main.c  # Main ESP32 application
│   └── CMakeLists.txt
│
├── components/                  # ESP-IDF custom components
│   └── drowsiness_alert/        # Drowsiness alert component
│       ├── led_control.h/c      # LED control module
│       ├── buzzer.h/c           # Buzzer control module
│       ├── serial_handler.h/c   # Serial communication
│       ├── alert_task.h/c       # Alert task
│       └── config.h             # Configuration
│
└── notebooks/                   # Jupyter notebooks
    └── model_training.ipynb    # Model training notebook
```

## Installation

### Python Dependencies

**Important:** On macOS, you must use a virtual environment to avoid system package conflicts.

#### Step 1: Create Virtual Environment

```bash
python3 -m venv venv
```

#### Step 2: Activate Virtual Environment

**On macOS/Linux:**

```bash
source venv/bin/activate
```

**On Windows:**

```bash
venv\Scripts\activate
```

You should see `(venv)` in your terminal prompt when activated.

#### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

#### Step 4: Verify Installation

```bash
python -c "import cv2, numpy, tensorflow, serial; print('✓ All dependencies installed!')"
```

#### Step 5: Grant Camera Permissions (macOS)

Before running detection scripts, grant camera access:

1. Open **System Settings** > **Privacy & Security** > **Camera**
2. Enable **Terminal** (or your Python IDE)
3. **Restart Terminal** for permissions to take effect

If Terminal is not in the list, run the script once and grant permission when macOS prompts you.

### ESP32 Setup

1. **Install ESP-IDF** (if not already installed)

   - Follow the [ESP-IDF installation guide](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/get-started/)

2. **Build and flash firmware:**

   ```bash
   cd main
   idf.py build flash monitor
   ```

3. **Hardware connections:**
   - Buzzer: GPIO 4
   - RGB LED (WS2812): GPIO 48
   - Serial: USB console at 115200 baud

## Usage

**Important:** Always activate the virtual environment before running scripts:

```bash
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate     # Windows
```

### Test Detection System (Without ESP32)

Test the detection system independently without ESP32 hardware:

```bash
python scripts/test_detection_only.py
```

This is the recommended way to test detection functionality first.

### Run Full Drowsiness Detection (With ESP32)

Run the complete system with ESP32 hardware integration:

```bash
python scripts/camera_detection.py
```

The script will:

- Prompt you to select ESP32 serial port (or skip if not connected)
- Start camera detection
- Send alerts to ESP32 when drowsiness is detected

### Test ESP32 Hardware Only

Test ESP32 LED and buzzer without running detection:

```bash
python scripts/test_drowsy_serial.py
```

Manually send DROWSY/AWAKE commands to test hardware.

### Deactivate Virtual Environment

When done, deactivate the virtual environment:

```bash
deactivate
```

## Package Usage

You can also import and use the package in your own code:

```python
from drowsiness_detector import (
    DetectionConfig,
    SerialCommunicator,
    FrameProcessor,
    DrowsinessDetector,
    AlertManager
)

# Initialize components
config = DetectionConfig()
detector = DrowsinessDetector(config, "models/eye_model_int8.tflite")
# ... etc
```

## Components

- **DetectionConfig**: Centralized configuration
- **SerialCommunicator**: ESP32 communication handler
- **FrameProcessor**: Face/eye detection and preprocessing
- **DrowsinessDetector**: ML inference and state management
- **AlertManager**: Multi-modal alert system

## Troubleshooting

### Camera Permission Issues (macOS)

If you see "not authorized to capture video" error:

1. **Grant camera permission:**

   - System Settings > Privacy & Security > Camera
   - Enable Terminal (or your Python IDE)
   - **Restart Terminal** after granting permission

2. **Check if camera is in use:**

   - Close other apps using the camera (Zoom, FaceTime, etc.)

3. **Try different camera index:**
   - The script automatically tries cameras 0, 1, and 2

### Common Issues

- **Virtual environment not activating:** Use `. venv/bin/activate` instead
- **Import errors:** Make sure virtual environment is activated and dependencies are installed
- **Model not found:** Train the model using `notebooks/model_training.ipynb`
- **ESP32 not detected:** Check USB connection and drivers

## License

[Add your license here]
