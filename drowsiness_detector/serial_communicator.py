"""
Serial communication module for ESP32 integration.
Handles serial port management and command sending.
"""

import time
import serial
import serial.tools.list_ports

from drowsiness_detector.config import DetectionConfig


class SerialCommunicator:
    """Handles serial communication with ESP32"""
    
    def __init__(self, config: DetectionConfig):
        self.config = config
        self.serial_port = None
    
    def list_serial_ports(self):
        """List all available serial ports"""
        ports = serial.tools.list_ports.comports()
        return [(port.device, port.description) for port in ports]
    
    def setup_connection(self):
        """Setup serial connection to ESP32"""
        ports = self.list_serial_ports()
        
        if not ports:
            print("No serial ports found!")
            return None
        
        print("\nAvailable Serial Ports:")
        print("-" * 60)
        for i, (device, description) in enumerate(ports, 1):
            print(f"{i}. {device} - {description}")
        print("-" * 60)
        
        choice = input("\nSelect port number (or press Enter to skip serial): ").strip()
        
        if choice == "":
            print("Serial communication disabled - running without ESP32 connection")
            return None
        
        try:
            port_index = int(choice) - 1
            port = ports[port_index][0]
            
            self.serial_port = serial.Serial(
                port=port,
                baudrate=self.config.SERIAL_BAUDRATE,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=self.config.SERIAL_TIMEOUT
            )
            
            print(f"\nConnected to {port} at {self.config.SERIAL_BAUDRATE} baud")
            print("Serial communication enabled!")
            
            # Send START command to ESP32
            self.send_command("START")
            time.sleep(0.5)
            
            return self.serial_port
            
        except Exception as e:
            print(f"Error connecting to serial port: {e}")
            print("Continuing without serial connection...")
            return None
    
    def send_command(self, command: str) -> bool:
        """Send command to ESP32 over serial"""
        if self.serial_port is not None and self.serial_port.is_open:
            try:
                self.serial_port.write((command + '\r\n').encode('utf-8'))
                self.serial_port.flush()
                return True
            except Exception as e:
                print(f"Serial send error: {e}")
                return False
        return False
    
    def is_connected(self) -> bool:
        """Check if serial connection is active"""
        return self.serial_port is not None and self.serial_port.is_open
    
    def close(self):
        """Close serial connection"""
        if self.serial_port and self.serial_port.is_open:
            self.send_command("AWAKE")  # Clear any alerts
            self.serial_port.close()
            print("Serial connection closed")


