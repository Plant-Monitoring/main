#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

#define RX 16
#define TX 17

struct SensorData {
  int a1, a2, a3;
  int temp;
  bool valid;
};

String  stm2RxLine = ""; 
SensorData data = {0, 0, 0, 0, false};

SensorData parseLine(const char *line) {
  SensorData d = {0, 0, 0, 0, false};
  int n = sscanf(line, "A1: %d, A2: %d, A3: %d, t: %d",
                 &d.a1, &d.a2, &d.a3, &d.temp);
  d.valid = (n == 4);
  return d;
}

void printLine(SensorData d){
  char buf[64];
  snprintf(buf, sizeof(buf), "%d, %d, %d, %d", d.a1, d.a2, d.a3, d.temp);
  Serial.println(buf);
}

void pollSerial2(void) {
  while (Serial2.available()) {
      char c = Serial2.read();
      if (c == '\n') {
          if (stm2RxLine.length() > 0) {
              String line = stm2RxLine;
              stm2RxLine = "";
              data = parseLine(line.c_str());
              //printLine(data);
          }
      } else if (c != '\r') {
          if (stm2RxLine.length() < 255) stm2RxLine += c;
          else                            stm2RxLine = "";  
      }
  }
}

// ==========================================
// 1. CONFIGURATION (Edit these)
// ==========================================

const char* ssid = "your_ssid";
const char* password = "your_password";

// MQTT Broker Settings (Using public HiveMQ for demo, change for production)
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883; 
const char* mqtt_user = ""; // Leave blank for public brokers
const char* mqtt_pass = "";

// Unique Device ID (Must be unique on the broker)
const char* device_id = "ESP32_For_STM_Data"; 

// Topics (Structure: device_type/device_id/function)
const char* topic_telemetry = "esp32/ESP32_For_STM_Data/stm_data";   // Where we send sensor data
const char* topic_command   = "esp32/ESP32_For_STM_Data/cmd";    // Where we listen for commands
const char* topic_status    = "esp32/ESP32_For_STM_Data/status"; // LWT (Online/Offline)

// ==========================================
// 2. GLOBAL OBJECTS & VARIABLES
// ==========================================
WiFiClient espClient;
PubSubClient client(espClient);

// Timers for non-blocking delays
unsigned long lastMsgTime = 0;
const long interval = 1000; // Send data every 5 seconds

// ==========================================
// 3. SETUP WIFI
// ==========================================
void setup_wifi() {
  delay(10);
  Serial.println();
  Serial.print("Connecting to WiFi: ");
  Serial.println(ssid);

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("");
  Serial.println("WiFi connected");
  Serial.print("IP address: ");
  Serial.println(WiFi.localIP());
}

// ==========================================
// 4. CALLBACK (Handle Incoming Messages)
// ==========================================
void callback(char* topic, byte* payload, unsigned int length) {
  Serial.print("Message arrived [");
  Serial.print(topic);
  Serial.print("] ");

  // Convert payload to string for easier handling
  String message;
  for (int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  Serial.println(message);

  // -- Command Logic --
  // Example: If we receive "ON", turn on LED
  if (String(topic) == topic_command) {
    // if (message == "ON") {
    //   digitalWrite(LED_PIN, HIGH);
    //   // Feedback: Publish new state immediately
    //   client.publish(topic_telemetry, "{\"led\": \"ON\"}"); 
    // } else if (message == "OFF") {
    //   digitalWrite(LED_PIN, LOW);
    //   client.publish(topic_telemetry, "{\"led\": \"OFF\"}");
    // }
  }
}

// ==========================================
// 5. RECONNECT (The Engine Room)
// ==========================================
void reconnect() {
  // Loop until we're reconnected
  while (!client.connected()) {
    Serial.print("Attempting MQTT connection...");
    
    // --- LWT CONFIGURATION ---
    // define Last Will: Topic, QoS, Retain, Message
    // If this ESP32 dies, the Broker will post "offline" to the status topic automatically.
    
    if (client.connect(device_id, mqtt_user, mqtt_pass, topic_status, 1, true, "offline")) {
      Serial.println("connected");
      
      // Once connected, publish an announcement that we are alive (Retained = true)
      client.publish(topic_status, "online", true);
      
      // Resubscribe to command topics
      client.subscribe(topic_command);
    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      Serial.println(" try again in 5 seconds");
      delay(5000); // Blocking delay here is acceptable as we can't operate without connection
    }
  }
}

// ==========================================
// 6. MAIN SETUP
// ==========================================
void setup() {
  Serial.begin(115200);
  Serial2.begin(115200, SERIAL_8N1, RX, TX);
  delay(10);
  
  setup_wifi();
  
  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

// ==========================================
// 7. MAIN LOOP
// ==========================================
void loop() {
  // Ensure we stay connected
  if (!client.connected()) {
    reconnect();
  }
  client.loop(); // Keep MQTT alive

  // --- Non-Blocking Timer for Telemetry ---
  unsigned long now = millis();
  if (now - lastMsgTime > interval) {
    lastMsgTime = now;
    
    // Create a JSON Document
    JsonDocument doc; // ArduinoJson v7
    doc["device"] = device_id;
    doc["uptime"] = millis() / 1000;
    doc["wifi_rssi"] = WiFi.RSSI();
    
    // Add dynamic data (simulated sensor)
    pollSerial2();
    printLine(data);
    doc["a1"] = data.a1;
    doc["a2"] = data.a2;
    doc["a3"] = data.a3;
    doc["temp"] = data.temp;

    // Serialize JSON to String
    char buffer[256];
    serializeJson(doc, buffer);

    // Publish to MQTT
    Serial.print("Publishing data: ");
    Serial.println(buffer);
    client.publish(topic_telemetry, buffer);
  }
}