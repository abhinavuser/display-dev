// ESP32 Video Player for SSD1306 OLED Display
// Plays 128x64 1-bit video at 30 FPS directly from PROGMEM
//
// Wiring:
//   ESP32 3.3V --> OLED VCC
//   ESP32 GND  --> OLED GND
//   GPIO 21    --> OLED SDA
//   GPIO 22    --> OLED SCL

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "video_data.h" // Contains the video array

// ──────────────────────────────────────────
// Hardware pins (I2C)
// ──────────────────────────────────────────
#define I2C_SDA        21
#define I2C_SCL        22

// ──────────────────────────────────────────
// Display parameters
// ──────────────────────────────────────────
#define SCREEN_WIDTH   128
#define SCREEN_HEIGHT  64
#define OLED_ADDRESS   0x3C

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

// ──────────────────────────────────────────
// Video parameters
// ──────────────────────────────────────────
#define FRAME_WIDTH    128
#define FRAME_HEIGHT   64
#define TARGET_FPS     30
#define BYTES_PER_FRAME  (FRAME_WIDTH * FRAME_HEIGHT / 8)   // 1024 bytes
#define FRAME_DELAY_MS   (1000 / TARGET_FPS)                // ~33 ms

// ──────────────────────────────────────────
// Global state
// ──────────────────────────────────────────
uint32_t totalFrames  = 0;
uint32_t currentFrame = 0;
uint32_t frameOffset  = 0;

// ──────────────────────────────────────────
// Render one raw-binary frame to the OLED
// ──────────────────────────────────────────
void displayFrame(const uint8_t* frameData) {
    display.clearDisplay();
    
    // Draw the 1-bit row-major bitmap directly. 
    // Adafruit_GFX handles the translation to the SSD1306 column-major buffer.
    display.drawBitmap(0, 0, frameData, FRAME_WIDTH, FRAME_HEIGHT, SSD1306_WHITE);

    display.display();
}

// ──────────────────────────────────────────
// setup()
// ──────────────────────────────────────────
void setup() {
    Serial.begin(115200);
    delay(100);
    Serial.println("\n\n=== ESP32 Video Player ===");

    // ── I2C & display ──────────────────────
    Wire.begin(I2C_SDA, I2C_SCL);
    Wire.setClock(400000); // 400kHz I2C (Standard fast mode, 800kHz might cause errors)
    
    Serial.println("Initializing display...");
    if (!display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS)) {
        Serial.println("[ERROR] SSD1306 allocation failed!");
        while (1) { delay(1000); }
    }

    // Lower contrast to prevent brownout crashes on bright frames, 
    // but keep it high enough to actually see the screen.
    display.ssd1306_command(0x81); // SSD1306_SETCONTRAST
    display.ssd1306_command(0x40); // Moderate contrast (0x40)

    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 0);
    display.println("Initializing...");
    display.display();

    // ── Video Info ─────────────────────────
    totalFrames = video_data_len / BYTES_PER_FRAME;

    Serial.println("\n=== Video Info ===");
    Serial.printf("  Total frames: %u\n",             totalFrames);
    Serial.printf("  Duration    : %.1f s @ %d FPS\n",
                  totalFrames / (float)TARGET_FPS, TARGET_FPS);

    // Ready message
    display.clearDisplay();
    display.setCursor(0, 0);  display.println("Video ready!");
    display.setCursor(0, 10); display.print("Frames: "); display.println(totalFrames);
    display.setCursor(0, 30); display.print("FPS:    "); display.println(TARGET_FPS);
    display.display();
    delay(2000);

    Serial.println("\nStarting playback...");
}

// ──────────────────────────────────────────
// loop()
// ──────────────────────────────────────────
void loop() {
    static uint32_t lastFrameTime = 0;

    uint32_t now = millis();
    if (now - lastFrameTime < FRAME_DELAY_MS) {
        yield();  // Let FreeRTOS IDLE task run to reset watchdogs
        return;   // Not time for next frame yet
    }
    lastFrameTime = now;

    if (frameOffset + BYTES_PER_FRAME <= video_data_len) {
        displayFrame(&video_data[frameOffset]);
        frameOffset += BYTES_PER_FRAME;
        currentFrame++;

        // Print progress every second (~30 frames)
        if (currentFrame % TARGET_FPS == 0) {
            Serial.printf("Frame %u / %u  (%.0f%%)\n",
                          currentFrame, totalFrames,
                          (currentFrame * 100.0f) / totalFrames);
        }
    } else {
        // ── End of video → loop ────────────
        Serial.println("\nEnd of video - looping...");
        frameOffset = 0;
        currentFrame = 0;

        display.clearDisplay();
        display.setCursor(0, 0);
        display.println("Looping...");
        display.display();
        delay(500);
    }
}
