#include <TinyGPS++.h>

// The TinyGPS++ object
TinyGPSPlus gps;

// Use Hardware Serial 2 (RX2 = 16, TX2 = 17)
HardwareSerial SerialGPS(2);

void setup() {
  Serial.begin(115200);
  
  // GPS modules usually run at 9600 baud
  SerialGPS.begin(9600, SERIAL_8N1, 16, 17); 

  Serial.println("ESP32 GPS Initializing...");
}

void displayInfo() {
  if (gps.location.isValid()) {
    Serial.print("Latitude: ");
    Serial.println(gps.location.lat(), 6);
    Serial.print("Longitude: ");
    Serial.println(gps.location.lng(), 6);
    Serial.print("Altitude: ");
    Serial.println(gps.altitude.meters());
  } else {
    Serial.println("Waiting for Satellite Fix...");
  }
  
  Serial.print("Satellites: ");
  Serial.println(gps.satellites.value());
  Serial.println("---");
  delay(1000);
}

void loop() {
  // Feed the GPS data into the library
  while (SerialGPS.available() > 0) {
    if (gps.encode(SerialGPS.read())) {
      displayInfo();
    }
  }

  // If after 5 seconds no data is received, check wiring
  if (millis() > 5000 && gps.charsProcessed() < 10) {
    Serial.println("No GPS detected: check wiring.");
    delay(5000);
  }
}



