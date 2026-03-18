#include "driver/twai.h"
#include <Arduino.h>

#define CAN_TX GPIO_NUM_21
#define CAN_RX GPIO_NUM_22
#define ADXL_X 32
#define ADXL_Y 33
#define ADXL_Z 34
#define CURRENT 36


void setup() {

  Serial.begin(115200);
  analogReadResolution(12);  // ESP32 default 12-bit (0–4095)


  twai_general_config_t g_config =
      TWAI_GENERAL_CONFIG_DEFAULT(CAN_TX, CAN_RX, TWAI_MODE_NORMAL);

  twai_timing_config_t t_config = TWAI_TIMING_CONFIG_500KBITS();
  twai_filter_config_t f_config = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  twai_driver_install(&g_config, &t_config, &f_config);
  twai_start();
}

void loop() {

  // ------------------- ID 0x100 -------------------
  twai_message_t msg1;

  msg1.identifier = 0x100;
  msg1.extd = 0;
  msg1.rtr = 0;
  msg1.data_length_code = 8;

  int temp     = random(50, 100);   // 25.0–35.0°C ×10
  // int current  = random(100, 200);
  int current = analogRead(CURRENT);
  int voltage  = random(400, 500);
  int humidity = random(300, 600);   // 30–60% ×10
  float scale = 578.0;
  msg1.data[0] = temp >> 8;
  msg1.data[1] = temp & 0xFF;

  msg1.data[2] = current >> 8;
  msg1.data[3] = current & 0xFF;

  msg1.data[4] = voltage >> 8;
  msg1.data[5] = voltage & 0xFF;

  msg1.data[6] = humidity >> 8;
  msg1.data[7] = humidity & 0xFF;

  if (twai_transmit(&msg1, pdMS_TO_TICKS(1000)) == ESP_OK) {
    Serial.println("ID 0x100 Sent");
  } else {
    Serial.println("ID 0x100 Failed");
  }

  delay(50);  // small gap between frames


  // ------------------- ID 0x200 -------------------
  twai_message_t msg2;

  msg2.identifier = 0x200;
  msg2.extd = 0;
  msg2.rtr = 0;
  msg2.data_length_code = 7;

  // int speed = random(0, 300);
  // int ax    = random(-200, 200);
  // int ay    = random(-200, 200);
  // int az    = random(-200, 200);
  int rawX = analogRead(ADXL_X);
  int rawY = analogRead(ADXL_Y);
  int rawZ = analogRead(ADXL_Z);

// Convert to signed centered value
float xT = (rawX - 2048)/578.0;
float yT = (rawY - 1900)/578.0;
float zT = (rawZ - 2048)/578.0;
  //int [t_xG, t_yG, t_zG] = [xG*100, yG*100, zG*100];
  // transmit the data 
  int ax= xT*100;
  int ay=yT*100;
  int az=zT*100;
  // // Output to Serial Plotter/Monitor
  //  Serial.print("X: "); Serial.print(ax); Serial.print("g  |  ");
  //  Serial.print("Y: "); Serial.print(ay); Serial.print("g  |  ");
  //  Serial.print("Z: "); Serial.println(az); Serial.print("g  |  ");
  //  Serial.print("for my own use:"); Serial.print(xRaw); Serial.print("g  |  ");Serial.print(yRaw);Serial.print("g  |  "); Serial.print(zRaw);Serial.print("g  |  ");

  //  delay(200); // Adjust sampling rate as needed
  uint8_t battery = random(70, 75);

  msg2.data[0] = ax >> 8;
  msg2.data[1] = ax & 0xFF;

  msg2.data[2] = ay >> 8;
  msg2.data[3] = ay & 0xFF;

  msg2.data[4] = az >> 8;
  msg2.data[5] = az & 0xFF;

  msg2.data[6] = battery;

  if (twai_transmit(&msg2, pdMS_TO_TICKS(1000)) == ESP_OK) {
    Serial.println("ID 0x200 Sent");
  } else {
    Serial.println("ID 0x200 Failed");
  }

  delay(100);
}
