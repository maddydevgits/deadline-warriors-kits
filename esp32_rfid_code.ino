/*
 * ESP32 RFID Fashion Bot Integration
 * 
 * Hardware Requirements:
 * - ESP32 Development Board
 * - RC522 RFID Reader Module
 * - RFID Tags/Cards
 * - WiFi Connection
 * 
 * Connections:
 * RC522    ESP32
 * VCC  ->  3.3V
 * GND  ->  GND
 * RST  ->  GPIO 22
 * SS   ->  GPIO 21
 * MOSI ->  GPIO 23
 * MISO ->  GPIO 19
 * SCK  ->  GPIO 18
 * 
 * Libraries Required:
 * - MFRC522 (RFID library)
 * - WiFi (built-in)
 * - HTTPClient (built-in)
 * - ArduinoJson (install from Library Manager)
 * - RFID Tags are 5B009504 (Small), 07727005 (White Tag)
 */

 #include <WiFi.h>
 #include <HTTPClient.h>
 #include <ArduinoJson.h>
 #include <MFRC522.h>
 
 // WiFi Configuration
 const char* ssid = "ACTFIBERNET";
 const char* password = "act12345";
 
 // Server Configuration
 const char* serverURL = "http://192.168.0.102:5001/esp32/rfid";
 // Replace YOUR_SERVER_IP with your computer's IP address
 // Example: "http://192.168.1.100:5000/esp32/rfid"
 
 // RFID Configuration
 #define RST_PIN 22
 #define SS_PIN 21
 MFRC522 mfrc522(SS_PIN, RST_PIN);
 
 #define LED_BUILTIN 2
 
 // Variables
 String lastScannedTag = "";
 unsigned long lastScanTime = 0;
 const unsigned long scanDelay = 2000; // 2 seconds delay between scans
 unsigned long lastHeartbeat = 0;
 const unsigned long heartbeatInterval = 30000; // 30 seconds heartbeat
 String esp32Id = WiFi.macAddress();
 
 void setup() {
   Serial.begin(115200);
   
   // Initialize RFID
   SPI.begin();
   mfrc522.PCD_Init();
   
   // Connect to WiFi
   WiFi.begin(ssid, password);
   Serial.print("Connecting to WiFi");
   
   while (WiFi.status() != WL_CONNECTED) {
     delay(500);
     Serial.print(".");
   }
   
   Serial.println();
   Serial.println("WiFi connected!");
   Serial.print("IP address: ");
   Serial.println(WiFi.localIP());
   
   // Test server connection
   testServerConnection();
   
   Serial.println("RFID Fashion Bot Ready!");
   Serial.println("Place RFID tag on reader...");
 }
 
 void loop() {
   // Send heartbeat every 30 seconds
   if (millis() - lastHeartbeat > heartbeatInterval) {
     sendHeartbeat();
     lastHeartbeat = millis();
   }
   
   // Check for RFID tags
   if (mfrc522.PICC_IsNewCardPresent() && mfrc522.PICC_ReadCardSerial()) {
     String rfidTag = getRFIDTag();
     
     // Avoid duplicate scans
     if (rfidTag != lastScannedTag || millis() - lastScanTime > scanDelay) {
       Serial.println("RFID Tag Detected: " + rfidTag);
       
       // Send to server
       sendRFIDToServer(rfidTag);
       
       lastScannedTag = rfidTag;
       lastScanTime = millis();
     }
     
     // Halt PICC
     mfrc522.PICC_HaltA();
     mfrc522.PCD_StopCrypto1();
   }
   
   delay(100);
 }
 
 String getRFIDTag() {
   String tag = "";
   for (byte i = 0; i < mfrc522.uid.size; i++) {
     if (mfrc522.uid.uidByte[i] < 0x10) {
       tag += "0";
     }
     tag += String(mfrc522.uid.uidByte[i], HEX);
   }
   tag.toUpperCase();
   return tag;
 }
 
 void sendRFIDToServer(String rfidTag) {
   if (WiFi.status() == WL_CONNECTED) {
     HTTPClient http;
     http.begin(serverURL);
     http.addHeader("Content-Type", "application/json");
     
     // Create JSON payload
     DynamicJsonDocument doc(1024);
     doc["rfid_tag"] = rfidTag;
     doc["timestamp"] = millis();
     doc["esp32_id"] = WiFi.macAddress();
     
     String jsonString;
     serializeJson(doc, jsonString);
     
     Serial.println("Sending to server: " + jsonString);
     
     int httpResponseCode = http.POST(jsonString);
     
     if (httpResponseCode > 0) {
       String response = http.getString();
       Serial.println("Server Response (" + String(httpResponseCode) + "): " + response);
       
       // Parse response
       DynamicJsonDocument responseDoc(1024);
       deserializeJson(responseDoc, response);
       
       if (responseDoc["success"]) {
         Serial.println("✅ Successfully scanned: " + responseDoc["clothing"]["name"].as<String>());
         Serial.println("   Category: " + responseDoc["clothing"]["category"].as<String>());
         Serial.println("   Usage Count: " + String(responseDoc["clothing"]["usage_count"].as<int>()));
         
         // Blink LED or buzzer to indicate success
         blinkSuccess();
       } else {
         Serial.println("❌ Error: " + responseDoc["error"].as<String>());
         blinkError();
       }
     } else {
       Serial.println("❌ HTTP Error: " + String(httpResponseCode));
       blinkError();
     }
     
     http.end();
   } else {
     Serial.println("❌ WiFi not connected!");
   }
 }
 
 void testServerConnection() {
   HTTPClient http;
   http.begin("http://192.168.0.102:5001:5001/esp32/status");
   
   int httpResponseCode = http.GET();
   
   if (httpResponseCode > 0) {
     String response = http.getString();
     Serial.println("Server Status Response: " + response);
     
     DynamicJsonDocument doc(1024);
     deserializeJson(doc, response);
     
     if (doc["status"] == "online") {
       Serial.println("✅ Server connection successful!");
       Serial.println("   Total clothes: " + String(doc["total_clothes"].as<int>()));
       Serial.println("   Clothes with RFID: " + String(doc["clothes_with_rfid"].as<int>()));
     }
   } else {
     Serial.println("❌ Server connection failed!");
     Serial.println("   Please check server URL and ensure Flask app is running");
   }
   
   http.end();
 }
 
 void blinkSuccess() {
   // Blink built-in LED 3 times for success
   for (int i = 0; i < 3; i++) {
     digitalWrite(LED_BUILTIN, HIGH);
     delay(200);
     digitalWrite(LED_BUILTIN, LOW);
     delay(200);
   }
 }
 
 void sendHeartbeat() {
   if (WiFi.status() == WL_CONNECTED) {
     HTTPClient http;
     http.begin("http://192.168.0.102:5001/esp32/heartbeat");
     http.addHeader("Content-Type", "application/json");
     
     // Create JSON payload
     DynamicJsonDocument doc(512);
     doc["esp32_id"] = esp32Id;
     doc["timestamp"] = millis();
     doc["wifi_rssi"] = WiFi.RSSI();
     
     String jsonString;
     serializeJson(doc, jsonString);
     
     int httpResponseCode = http.POST(jsonString);
     
     if (httpResponseCode > 0) {
       Serial.println("Heartbeat sent successfully");
     } else {
       Serial.println("Heartbeat failed: " + String(httpResponseCode));
     }
     
     http.end();
   }
 }
 
 void blinkError() {
   // Blink built-in LED 5 times for error
   for (int i = 0; i < 5; i++) {
     digitalWrite(LED_BUILTIN, HIGH);
     delay(100);
     digitalWrite(LED_BUILTIN, LOW);
     delay(100);
   }
 }
 
 // Optional: Add button to manually test connection
 void checkManualTest() {
   // Add a button connected to GPIO 0 (BOOT button)
   if (digitalRead(0) == LOW) {
     delay(50); // Debounce
     if (digitalRead(0) == LOW) {
       Serial.println("Manual test triggered");
       testServerConnection();
       while (digitalRead(0) == LOW) {
         delay(10); // Wait for button release
       }
     }
   }
 }
 