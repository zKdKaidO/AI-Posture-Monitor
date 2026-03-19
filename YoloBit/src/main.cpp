#include <Arduino.h>
#include "global.h"
#include "TaskReceiveAI.h"

const int LDR_PIN = 34;     // Will need updating for ESP32-S3 later
const int LED_PIN = 25;     // Will need updating for ESP32-S3 later
const int BUZZER_PIN = 48;  // YoloBit v5 built-in buzzer

volatile int globalLightValue = 0;
volatile int globalPwmValue = 0;
String globalCmd = "...";
SemaphoreHandle_t serialMutex;

void setup() {
    Serial.begin(115200);
    delay(3000);
    Serial.println("=== Smart Table Booting ===");

    serialMutex = xSemaphoreCreateMutex();

    xTaskCreatePinnedToCore(taskReceiveAI, "Task_Receive_AI", 4096, NULL, 1, NULL, 1);

    Serial.println("=== Ready! Waiting for AI commands (0/1/2) ===");
}

void loop() {
    vTaskDelay(pdMS_TO_TICKS(1000));
}
