#include "TaskReceiveAI.h"
#include "global.h"

#define BUZZER_PWM_CHANNEL 0
#define BUZZER_FREQ 2000
#define BUZZER_RES 8

void taskReceiveAI(void *pvParameters) {
    // Setup PWM for passive buzzer on GPIO 48
    ledcSetup(BUZZER_PWM_CHANNEL, BUZZER_FREQ, BUZZER_RES);
    ledcAttachPin(BUZZER_PIN, BUZZER_PWM_CHANNEL);
    ledcWrite(BUZZER_PWM_CHANNEL, 0); // Start silent

    for (;;) {
        // 1. Read Serial Command from Python app
        if (Serial.available() > 0) {
            char cmd = Serial.read(); 
            
            // Only process valid command characters
            if (cmd == '0' || cmd == '1' || cmd == '2') {
                if (xSemaphoreTake(serialMutex, portMAX_DELAY) == pdTRUE) {
                    if (cmd == '1') {
                        globalCmd = "WARN"; 
                    } 
                    else if (cmd == '0') {
                        globalCmd = "AUTO"; 
                    }
                    else if (cmd == '2') {
                        globalCmd = "IDLE"; 
                    }
                    xSemaphoreGive(serialMutex);
                }
            }
        }

        // 2. Control buzzer based on current state
        String currentCmd;
        if (xSemaphoreTake(serialMutex, portMAX_DELAY) == pdTRUE) {
            currentCmd = globalCmd;
            xSemaphoreGive(serialMutex);
        }

        if (currentCmd == "WARN") {
            // Beeping pattern: ON 200ms, OFF 200ms
            if ((millis() / 200) % 2 == 0) {
                ledcWrite(BUZZER_PWM_CHANNEL, 128); // 50% duty = sound
            } else {
                ledcWrite(BUZZER_PWM_CHANNEL, 0);   // silent
            }
        } 
        else {
            ledcWrite(BUZZER_PWM_CHANNEL, 0); // silent
        }
        
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}
