import serial

s = serial.Serial(port='/dev/ttyACM0', baudrate=115200, timeout=1)

while True:
    try:
        print(s.readline())
    except KeyboardInterrupt:
        break