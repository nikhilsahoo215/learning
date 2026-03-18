#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// ------------------ LoRa UART ------------------
#define RX_PIN 16
#define TX_PIN 17
#define M0_PIN 21
#define M1_PIN 19

// ------------------ WiFi ------------------
const char* ssid = "libu";
const char* password = "123456789";

// ------------------ MQTT ------------------
const char* mqtt_server = "10.172.97.245";   // Laptop IP
const int mqtt_port = 1883;

WiFiClient espClient;
PubSubClient client(espClient);

String incoming = "";

// ------------------------------------------------
// MQTT Reconnect Function
// ------------------------------------------------
void reconnectMQTT() {

  while (!client.connected()) {

    Serial.print("Connecting to MQTT...");

    if (client.connect("ESP32_LoRa_Gateway")) {
      Serial.println("Connected!");
    } else {
      Serial.print("Failed, rc=");
      Serial.println(client.state());
      delay(2000);
    }
  }
}

// ------------------------------------------------
// Setup
// ------------------------------------------------
void setup() {

  Serial.begin(115200);

  // LoRa UART
  Serial2.begin(9600, SERIAL_8N1, RX_PIN, TX_PIN);

  pinMode(M0_PIN, OUTPUT);
  pinMode(M1_PIN, OUTPUT);

  digitalWrite(M0_PIN, LOW);
  digitalWrite(M1_PIN, LOW);   // NORMAL MODE

  Serial.println("LoRa Receiver Ready");

  // WiFi Connect
  WiFi.begin(ssid, password);

  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi Connected!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());

  client.setServer(mqtt_server, mqtt_port);
}

// ------------------------------------------------
// Main Loop
// ------------------------------------------------
void loop() {

  if (!client.connected()) {
    reconnectMQTT();
  }

  client.loop();

  while (Serial2.available()) {

    char c = Serial2.read();

    // Start capturing only if JSON begins
    if (c == '{') {
        incoming = "";
    }

    incoming += c;

    if (c == '}') {   // JSON complete

        Serial.println("\nReceived JSON:");
        Serial.println(incoming);

        StaticJsonDocument<256> doc;
        DeserializationError error = deserializeJson(doc, incoming);

        if (!error) {

            const char* node = doc["node"];
            if (node != nullptr) {

                String topic = "hyperloop/";
                topic += node;

                client.publish(topic.c_str(), incoming.c_str());

                Serial.print("Published to topic: ");
                Serial.println(topic);
            }

        } else {
            Serial.println("JSON Parse Failed!");
        }

        incoming = "";
    }
}


  // Read LoRa Data
  // while (Serial2.available()) {

  //   char c = Serial2.read();

  //   if (c == '\n') {

  //     Serial.println("\nReceived JSON:");
  //     Serial.println(incoming);

  //     // ---------------- Parse JSON ----------------
  //     StaticJsonDocument<256> doc;
  //     DeserializationError error = deserializeJson(doc, incoming);

  //     if (!error) {

  //       const char* node = doc["node"];

  //       if (node != nullptr) {

  //         String topic = "hyperloop/";
  //         topic += node;

  //         client.publish(topic.c_str(), incoming.c_str());

  //         Serial.print("Published to topic: ");
  //         Serial.println(topic);

  //       } else {
  //         Serial.println("Node field missing!");
  //       }

  //     } else {
  //       Serial.println("JSON Parse Failed!");
  //     }

  //     incoming = "";   // Clear buffer
  //   }
  //   else {
  //     incoming += c;
  //   }
  // }
}
