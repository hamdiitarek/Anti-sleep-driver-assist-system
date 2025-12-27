"""
Configuration module for drowsiness detection system.
Centralizes all configuration parameters.
"""


class DetectionConfig:
    """Centralized configuration for drowsiness detection system"""
    
    # Image processing
    IMG_SIZE = 24
    
    # Detection thresholds (using loop values as they override top-level)
    DROWSY_THRESHOLD = 15
    STATE_CHANGE_THRESHOLD = 5
    HISTORY_SIZE = 10
    THRESHOLD_OPEN_TO_CLOSED = 0.5
    THRESHOLD_CLOSED_TO_OPEN = 0.5
    SERIAL_SEND_INTERVAL = 1.0  # Send serial command every 1 second during drowsiness
    
    # Alert settings
    SOUND_ALERT_INTERVAL = 3.0  # Play sound alert every 3 seconds
    NO_DETECTION_RESET_THRESHOLD = 15  # Reset state after this many frames without detection
    
    # Face detection parameters
    FACE_SCALE_FACTOR = 1.05
    FACE_MIN_NEIGHBORS = 4
    FACE_MIN_SIZE = (80, 80)
    
    # Eye detection parameters
    EYE_SCALE_FACTOR = 1.03
    EYE_MIN_NEIGHBORS = 4
    EYE_MIN_SIZE = (20, 15)
    EYE_REGION_START_RATIO = 0.15
    EYE_REGION_END_RATIO = 0.55
    EYE_PADDING = 8
    
    # Eye validation parameters
    EYE_ASPECT_RATIO_MIN = 0.7
    EYE_ASPECT_RATIO_MAX = 3.0
    EYE_HORIZONTAL_POS_MIN = 0.1
    EYE_HORIZONTAL_POS_MAX = 0.9
    EYE_VERTICAL_POS_MIN = 0.05
    EYE_VERTICAL_POS_MAX = 0.95
    EYE_MIN_WIDTH = 20
    EYE_MIN_HEIGHT = 12
    EYE_VERTICAL_ALIGNMENT_THRESHOLD = 20
    
    # Image preprocessing
    CLAHE_CLIP_LIMIT = 2.0
    CLAHE_TILE_GRID_SIZE = (8, 8)
    GAUSSIAN_BLUR_KERNEL = (3, 3)
    BILATERAL_FILTER_D = 5
    BILATERAL_FILTER_SIGMA_COLOR = 50
    BILATERAL_FILTER_SIGMA_SPACE = 50
    
    # Serial communication
    SERIAL_BAUDRATE = 115200
    SERIAL_TIMEOUT = 1


