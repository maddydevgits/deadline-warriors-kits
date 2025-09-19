# ESP32 RFID Integration Setup Guide

This guide will help you set up your ESP32 with RFID scanner for live clothing tracking in the Fashion Bot.

## Hardware Requirements

### ESP32 Development Board
- ESP32 DevKit V1 or similar
- Built-in WiFi capability
- USB cable for programming

### RC522 RFID Reader Module
- MFRC522 chip
- 13.56 MHz frequency
- Compatible with ISO14443A cards/tags

### RFID Tags/Cards
- ISO14443A compatible
- 13.56 MHz frequency
- Can be cards, key fobs, or stickers

## Hardware Connections

Connect the RC522 RFID module to your ESP32 as follows:

| RC522 Pin | ESP32 Pin | Description |
|-----------|-----------|-------------|
| VCC       | 3.3V      | Power supply |
| GND       | GND       | Ground |
| RST       | GPIO 22   | Reset pin |
| SS/SDA    | GPIO 21   | Slave select |
| MOSI      | GPIO 23   | Master out, slave in |
| MISO      | GPIO 19   | Master in, slave out |
| SCK       | GPIO 18   | Serial clock |

## Software Setup

### 1. Install Arduino IDE
- Download from [arduino.cc](https://www.arduino.cc/en/software)
- Install ESP32 board support:
  - Go to File → Preferences
  - Add this URL to Additional Board Manager URLs:
    ```
    https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
    ```
  - Go to Tools → Board → Boards Manager
  - Search for "ESP32" and install "ESP32 by Espressif Systems"

### 2. Install Required Libraries
Open Arduino IDE and install these libraries via Library Manager (Tools → Manage Libraries):

1. **MFRC522** by Miguel Balboa
   - Search for "MFRC522"
   - Install the library by Miguel Balboa

2. **ArduinoJson** by Benoit Blanchon
   - Search for "ArduinoJson"
   - Install version 6.x or 7.x

### 3. Configure the Code

Open `esp32_rfid_code.ino` and update these settings:

```cpp
// WiFi Configuration
const char* ssid = "YOUR_WIFI_SSID";           // Your WiFi network name
const char* password = "YOUR_WIFI_PASSWORD";   // Your WiFi password

// Server Configuration
const char* serverURL = "http://YOUR_SERVER_IP:5000/esp32/rfid";
// Replace YOUR_SERVER_IP with your computer's IP address
// Example: "http://192.168.1.100:5000/esp32/rfid"
```

### 4. Find Your Server IP Address

**On Windows:**
```cmd
ipconfig
```
Look for "IPv4 Address" under your WiFi adapter.

**On macOS:**
```bash
ifconfig | grep "inet "
```
Look for your local IP address (usually starts with 192.168.x.x or 10.x.x.x).

**On Linux:**
```bash
ip addr show
```
Look for your local IP address.

### 5. Upload the Code

1. Connect ESP32 to your computer via USB
2. Select the correct board:
   - Tools → Board → ESP32 Arduino → ESP32 Dev Module
3. Select the correct port:
   - Tools → Port → (your ESP32 port)
4. Click Upload (→ button)

## Server Setup

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Flask Server
```bash
python app.py
```

The server will start on `http://localhost:5000` and listen for ESP32 connections.

### 3. Test the Connection

1. Open the RFID Monitor page: `http://localhost:5000/rfid_monitor`
2. Check that the ESP32 status shows "online"
3. Place an RFID tag on the reader
4. Watch for real-time updates in the browser

## Adding RFID Tags to Clothing

### 1. Add Clothing Items
1. Go to "Add Clothing" page
2. Fill in clothing details
3. **Important**: Add a unique RFID tag ID in the "RFID Tag" field
4. Save the clothing item

### 2. Physical RFID Tags
- Attach RFID stickers/cards to your clothing items
- Note down the RFID tag IDs (you can read them with the ESP32)
- Match the physical tag ID with the digital tag ID in the system

### 3. Reading RFID Tag IDs
To find the ID of a physical RFID tag:
1. Upload the ESP32 code
2. Open Serial Monitor (Tools → Serial Monitor)
3. Place the RFID tag on the reader
4. Note the tag ID that appears in the serial output
5. Use this ID when adding clothing items

## Troubleshooting

### ESP32 Won't Connect to WiFi
- Double-check WiFi credentials
- Ensure WiFi network is 2.4GHz (ESP32 doesn't support 5GHz)
- Check WiFi signal strength

### Server Connection Failed
- Verify server IP address is correct
- Ensure Flask server is running
- Check firewall settings
- Try accessing `http://YOUR_IP:5000/esp32/status` in browser

### RFID Reader Not Working
- Check all connections
- Ensure RC522 is powered with 3.3V (not 5V)
- Verify SPI connections
- Try different RFID tags

### No Real-time Updates
- Check WebSocket connection in browser developer tools
- Ensure Flask-SocketIO is installed
- Verify server is running with `socketio.run()`

## Advanced Features

### Custom RFID Tag Format
You can modify the `getRFIDTag()` function to format tag IDs differently:

```cpp
String getRFIDTag() {
  String tag = "";
  for (byte i = 0; i < mfrc522.uid.size; i++) {
    tag += String(mfrc522.uid.uidByte[i], HEX);
  }
  return tag; // Returns tag without separators
}
```

### Multiple RFID Readers
To use multiple RFID readers, modify the code to handle multiple MFRC522 instances:

```cpp
MFRC522 mfrc522_1(SS_PIN_1, RST_PIN_1);
MFRC522 mfrc522_2(SS_PIN_2, RST_PIN_2);
```

### LED/Buzzer Feedback
Add external LED or buzzer for better user feedback:

```cpp
#define LED_PIN 2
#define BUZZER_PIN 4

void blinkSuccess() {
  digitalWrite(LED_PIN, HIGH);
  tone(BUZZER_PIN, 1000, 200);
  delay(200);
  digitalWrite(LED_PIN, LOW);
  delay(200);
}
```

## Security Considerations

- Change default server credentials
- Use HTTPS in production
- Implement authentication for ESP32 endpoints
- Consider encrypting RFID tag data

## Support

If you encounter issues:
1. Check the Serial Monitor output for error messages
2. Verify all connections
3. Test with known working RFID tags
4. Check server logs for errors
5. Ensure all libraries are properly installed

Happy RFID scanning! 🏷️✨
