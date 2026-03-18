#include <Arduino.h>
#include <FlexCAN_T4.h>

FlexCAN_T4<CAN1, RX_SIZE_256, TX_SIZE_16> Can0;

#define M0_PIN 21
#define M1_PIN 19

void setup() {

  Serial.begin(115200);
  Serial2.begin(9600);   // LoRa

  pinMode(M0_PIN, OUTPUT);
  pinMode(M1_PIN, OUTPUT);

  digitalWrite(M0_PIN, LOW);
  digitalWrite(M1_PIN, LOW);

  Can0.begin();
  Can0.setBaudRate(500000);

  Serial.println("Gateway Ready");
}

void loop() {

  CAN_message_t msg;

  if (Can0.read(msg)) {

    if (msg.id == 0x100) {

      int temp = (msg.buf[0] << 8) | msg.buf[1];
      int current = (msg.buf[2] << 8) | msg.buf[3];
      int voltage =    (msg.buf[4] << 8) | msg.buf[5];
      int humidity =    (msg.buf[6] << 8) | msg.buf[7];

      String json = "{";
      json += "\"node\":\"battery\",";
      json += "\"current\":" + String(current) + ",";
      json += "\"voltage\":" + String(voltage) + ",";
      json += "\"temp\":" + String(temp) + ",";
      json += "\"humidity\":" + String(humidity);
      json += "}";

      Serial.println(json);
      Serial2.println(json);
    }

    delay(50);

    if (msg.id == 0x200) {

      int16_t ax = (int16_t)((msg.buf[0] << 8) | msg.buf[1]);
      int16_t ay = (int16_t)((msg.buf[2] << 8) | msg.buf[3]);
      int16_t az = (int16_t)((msg.buf[4] << 8) | msg.buf[5]);

      int battery = msg.buf[6];

      String json = "{";
      json += "\"node\":\"adxl\",";
      json += "\"acc_x\":" + String(ax) + ",";
      json += "\"acc_y\":" + String(ay) + ",";
      json += "\"acc_z\":" + String(az) + ",";
      json += "\"battery\":" + String(battery);
      json += "}";

      Serial.println(json);
      Serial2.println(json);
    }

    delay(50);

    if (msg.id == 0x201) {

      int ax_imu = (msg.buf[0] << 8) | msg.buf[1];
      int ay_imu = (msg.buf[2] << 8) | msg.buf[3];
      int az_imu = (msg.buf[4] << 8) | msg.buf[5];

      String json = "{";
      json += "\"node\":\"imu_acc\",";
      json += "\"acc_x_imu\":" + String(ax_imu) + ",";
      json += "\"acc_y_imu\":" + String(ay_imu) + ",";
      json += "\"acc_z_imu\":" + String(az_imu);
      json += "}";

      Serial.println(json);
      Serial2.println(json);
    }
    
    if (msg.id == 0x202) {

      int gx = (msg.buf[0] << 8) | msg.buf[1];
      int gy = (msg.buf[2] << 8) | msg.buf[3];
      int gz = (msg.buf[4] << 8) | msg.buf[5];
      int tg = (msg.buf[6] << 8) | msg.buf[7];

      String json = "{";
      json += "\"node\":\"imu_gyro\",";
      json += "\"gyro_x\":" + String(gx) + ",";
      json += "\"gyro_y\":" + String(gy) + ",";
      json += "\"gyro_z\":" + String(gz) + ",";
      json += "\"gyro_temp\":" + String(tg);
      json += "}";

      Serial.println(json);
      Serial2.println(json);
    }

    delay(100);  // prevent LoRa flooding
  }
}
