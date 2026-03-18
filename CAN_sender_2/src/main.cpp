#include <Wire.h>
#include <Arduino.h>
#include "driver/twai.h"

const int MPU = 0x68;

#define CAN_TX GPIO_NUM_17
#define CAN_RX GPIO_NUM_16

int16_t AccX, AccY, AccZ;
int16_t GyroX, GyroY, GyroZ;
int16_t TempRaw; // Variable for raw temperature

int16_t ax, ay, az;
int16_t gx, gy, gz;

void setup() {
  Serial.begin(115200);

  // Start I2C on ESP32
  Wire.begin(21, 22);

  // Wake up MPU6050
  Wire.beginTransmission(MPU);
  Wire.write(0x6B);
  Wire.write(0);
  Wire.endTransmission(true);

  Serial.println("MPU6050 Initialized");
  // -------- CAN INIT --------
  twai_general_config_t g_config =
      TWAI_GENERAL_CONFIG_DEFAULT(CAN_TX, CAN_RX, TWAI_MODE_NORMAL);

  twai_timing_config_t t_config = TWAI_TIMING_CONFIG_500KBITS();
  twai_filter_config_t f_config = TWAI_FILTER_CONFIG_ACCEPT_ALL();

  twai_driver_install(&g_config, &t_config, &f_config);
  twai_start();
}

void loop() {
  Wire.beginTransmission(MPU);
  Wire.write(0x3B);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU, 14, true);

  AccX = Wire.read() << 8 | Wire.read();
  AccY = Wire.read() << 8 | Wire.read();
  AccZ = Wire.read() << 8 | Wire.read();

  TempRaw = Wire.read() << 8 | Wire.read();

  GyroX = Wire.read() << 8 | Wire.read();
  GyroY = Wire.read() << 8 | Wire.read();
  GyroZ = Wire.read() << 8 | Wire.read();
  ax = AccX / 16384;
  ay = AccY / 16384;
  az = AccZ / 16384;

  gx = GyroX / 131.0;
  gy = GyroY / 131.0;
  gz = GyroZ / 131.0;

  twai_message_t msg_acc;

  msg_acc.identifier = 0x201;
  msg_acc.extd = 0;
  msg_acc.rtr = 0;
  msg_acc.data_length_code = 6;

  msg_acc.data[0] = AccX >> 8;
  msg_acc.data[1] = AccX & 0xFF;

  msg_acc.data[2] = AccY >> 8;
  msg_acc.data[3] = AccY & 0xFF;

  msg_acc.data[4] = AccZ >> 8;
  msg_acc.data[5] = AccZ & 0xFF;

  twai_transmit(&msg_acc, pdMS_TO_TICKS(100));

  delay(5);  // small spacing


  // ==========================
  // CAN FRAME 2 → Gyroscope
  // ID = 0x201
  // ==========================

  twai_message_t msg_gyro;

  msg_gyro.identifier = 0x202;
  msg_gyro.extd = 0;
  msg_gyro.rtr = 0;
  msg_gyro.data_length_code = 6;

  msg_gyro.data[0] = GyroX >> 8;
  msg_gyro.data[1] = GyroX & 0xFF;

  msg_gyro.data[2] = GyroY >> 8;
  msg_gyro.data[3] = GyroY & 0xFF;

  msg_gyro.data[4] = GyroZ >> 8;
  msg_gyro.data[5] = GyroZ & 0xFF;
  msg_gyro.data[6] = TempRaw >> 8;
  msg_gyro.data[7] = TempRaw & 0xFF;

  twai_transmit(&msg_gyro, pdMS_TO_TICKS(100));

  Serial.println("IMU Data Sent");

  delay(100);

  

  Serial.print("Accel(g): ");
  Serial.print(AccX); Serial.print(" , ");
  Serial.print(AccY); Serial.print(" , ");
  Serial.print(AccZ);

  Serial.print(" | Gyro(deg/s): ");
  Serial.print(GyroX); Serial.print(" , ");
  Serial.print(GyroY); Serial.print(" , ");
  Serial.println(GyroZ);

  Serial.println(TempRaw);

  delay(100);
}