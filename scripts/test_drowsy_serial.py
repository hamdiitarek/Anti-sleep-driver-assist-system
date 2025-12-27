#!/usr/bin/env python3
"""
Test script for ESP32 Drowsiness Alert System
Send DROWSY/AWAKE commands to test LED and buzzer
"""

import serial
import serial.tools.list_ports
import sys
import time
import threading

def list_serial_ports():
    """List all available serial ports"""
    ports = serial.tools.list_ports.comports()
    return [(port.device, port.description) for port in ports]

def select_port():
    """Allow user to select a serial port"""
    ports = list_serial_ports()
    
    if not ports:
        print("No serial ports found!")
        sys.exit(1)
    
    print("\nAvailable Serial Ports:")
    print("-" * 60)
    for i, (device, description) in enumerate(ports, 1):
        print(f"{i}. {device} - {description}")
    print("-" * 60)
    
    while True:
        try:
            choice = input("\nSelect port number (or press Enter for first port): ").strip()
            if choice == "":
                return ports[0][0]
            choice = int(choice)
            if 1 <= choice <= len(ports):
                return ports[choice - 1][0]
            else:
                print(f"Please enter a number between 1 and {len(ports)}")
        except (ValueError, IndexError):
            print("Invalid input. Please try again.")

def read_from_esp32(ser, running):
    """Continuously read and display messages from ESP32"""
    while running[0]:
        try:
            if ser.in_waiting > 0:
                data = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
                print(data, end='', flush=True)
        except Exception as e:
            if running[0]:
                print(f"\nError reading from ESP32: {e}")
            break
        time.sleep(0.01)

def main():
    print("=" * 60)
    print("ESP32 Drowsiness Alert System - Test Interface")
    print("=" * 60)
    
    port = select_port()
    baud_rate = 115200
    
    try:
        print(f"\nConnecting to {port} at {baud_rate} baud...")
        ser = serial.Serial(
            port=port,
            baudrate=baud_rate,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=1
        )
        
        time.sleep(2)
        print("Connected successfully!")
        
        # Send START command
        print("\nSending START command to ESP32...")
        ser.write(b'START\r\n')
        ser.flush()
        time.sleep(1)
        
        print("\n" + "=" * 60)
        print("Test Commands:")
        print("  DROWSY - Activate red LED and buzzer alert")
        print("  AWAKE  - Deactivate alert (green LED)")
        print("  quit   - Exit program")
        print("=" * 60 + "\n")
        
        # Start thread to read responses from ESP32
        running = [True]
        reader_thread = threading.Thread(target=read_from_esp32, args=(ser, running))
        reader_thread.daemon = True
        reader_thread.start()
        
        # Main loop
        while True:
            try:
                command = input("\nEnter command: ").strip().upper()
                
                if command == "QUIT":
                    print("\nExiting...")
                    break
                elif command in ["DROWSY", "AWAKE", "START"]:
                    ser.write((command + '\r\n').encode('utf-8'))
                    ser.flush()
                    print(f"Sent: {command}")
                elif command:
                    print("Invalid command! Use: DROWSY, AWAKE, or quit")
                    
            except KeyboardInterrupt:
                print("\n\nExiting...")
                running[0] = False
                break
            except Exception as e:
                print(f"Error: {e}")
                break
        
        running[0] = False
        time.sleep(0.5)
        ser.close()
        print("Connection closed.")
        
    except serial.SerialException as e:
        print(f"\nError opening serial port: {e}")
        print("Make sure:")
        print("  1. The ESP32 is connected and programmed")
        print("  2. The correct port is selected")
        print("  3. No other program is using the port")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()


