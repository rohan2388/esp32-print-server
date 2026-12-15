#pragma once
// Status shown on the board's WS2812 RGB LED (GPIO from CONFIG_PS_LED_GPIO).
typedef enum {
    LED_BOOT,          // dim white
    LED_WIFI_WAIT,     // yellow blink (0.5 s on / 0.5 s off): no Wi-Fi
    LED_READY_NO_PRN,  // amber, steady: online but no printer, so it can't print
    LED_READY,         // dim green, steady: all good
    LED_PRINTING,      // slow green pulse: a job is being transferred
    LED_ERROR,         // red blink: printer error / paper empty (highest priority)
    // plus: one short white flash whenever a job finishes
} led_state_t;

void status_led_start(void);           // R, G, B self-test, then runs the state task
void status_led_set(led_state_t s);    // base state (Wi-Fi / printer)
void status_led_set_rgb(int r, int g, int b, int seconds);  // manual override (0 s = clear)

// What the LED shows right now, e.g. "green", "amber", "off (idle)", "override". For /status.
const char *status_led_describe(void);
