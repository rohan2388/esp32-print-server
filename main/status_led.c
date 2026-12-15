#include "status_led.h"
#include "led_strip.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "print_server.h"
#include "usb_printer.h"

static const char *TAG = "led";
static led_strip_handle_t s_strip;
static volatile led_state_t s_state = LED_BOOT;
static volatile int s_or, s_og, s_ob;
static volatile int64_t s_override_until;   // us
static const char *volatile s_desc = "booting";

const char *status_led_describe(void) { return s_desc; }

static void put(int r, int g, int b)
{
    if (!s_strip) return;
    led_strip_set_pixel(s_strip, 0, r, g, b);
    led_strip_refresh(s_strip);
}

void status_led_set(led_state_t s) { s_state = s; }

void status_led_set_rgb(int r, int g, int b, int seconds)
{
    s_or = r; s_og = g; s_ob = b;
    s_override_until = seconds > 0 ? esp_timer_get_time() + (int64_t)seconds * 1000000 : 0;
}

static void led_task(void *arg)
{
    uint32_t last_jobs = 0;
    int port = -1;
    led_state_t prev = LED_BOOT;
    int64_t last_activity = esp_timer_get_time();
    bool was_override = false;
    for (uint32_t t = 0;; t++) {          // 50 ms ticks
        int64_t now = esp_timer_get_time();
        if (s_override_until && now < s_override_until) {
            put(s_or, s_og, s_ob);
            s_desc = "override";
            was_override = true;
            vTaskDelay(pdMS_TO_TICKS(50));
            continue;
        }
        if (was_override) { was_override = false; last_activity = now; }
        led_state_t st = s_state;
        print_stats_t ps;
        print_server_get_stats(&ps);
        if (st == LED_READY || st == LED_READY_NO_PRN) {
            usb_printer_info_t pi;
            usb_printer_get_info(&pi);
            st = pi.connected ? LED_READY : LED_READY_NO_PRN;
            // Poll printer status every 3 s, never during a job (the USB lock is busy then).
            if (!pi.connected) port = -1;
            else if (!ps.job_active && t % 60 == 0) port = usb_printer_port_status();
            if (ps.job_active) st = LED_PRINTING;
            // bit3 clear = error, bit5 set = paper empty. Errors override everything.
            if (port >= 0 && (!(port & 0x08) || (port & 0x20))) st = LED_ERROR;
        }
        // Anything happening counts as activity and wakes the LED.
        if (st != prev || ps.job_active) { prev = st; last_activity = now; }
        // A job just finished: one short white flash, then carry on.
        if (ps.jobs_total != last_jobs) {
            if (last_jobs || ps.jobs_total == 1) {
                put(60, 60, 60);
                vTaskDelay(pdMS_TO_TICKS(150));
            }
            last_jobs = ps.jobs_total;
            last_activity = now;
        }
        // Idle: steady "fine" states go dark. Problem states never do.
        if (CONFIG_PS_LED_IDLE_OFF_S > 0 && (st == LED_READY || st == LED_READY_NO_PRN) &&
            now - last_activity > (int64_t)CONFIG_PS_LED_IDLE_OFF_S * 1000000) {
            put(0, 0, 0);
            s_desc = "off (idle)";
            vTaskDelay(pdMS_TO_TICKS(50));
            continue;
        }
        bool half = (t / 10) % 2;               // 0.5 s on / 0.5 s off
        bool fast = (t / 4) % 2;                // 0.2 s on / 0.2 s off
        int tri = t % 40; tri = tri < 20 ? tri : 40 - tri;   // 0..20..0 over 2 s
        static const char *const NAMES[] = { "white (booting)", "yellow blink (no wifi)", "amber (no printer)",
                                             "green (ready)", "green pulse (printing)", "red blink (printer error)" };
        s_desc = NAMES[st];
        switch (st) {
        case LED_BOOT:         put(15, 15, 15); break;
        case LED_WIFI_WAIT:    half ? put(28, 22, 0) : put(0, 0, 0); break;
        case LED_READY_NO_PRN: put(30, 10, 0); break;
        case LED_READY:        put(0, 14, 0); break;
        case LED_PRINTING:     put(0, 2 + tri * 2, 0); break;     // 2..42 green breathing
        case LED_ERROR:        fast ? put(45, 0, 0) : put(0, 0, 0); break;
        }
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}

void status_led_start(void)
{
    if (CONFIG_PS_LED_GPIO < 0) return;
    led_strip_config_t sc = {
        .strip_gpio_num = CONFIG_PS_LED_GPIO,
        .max_leds = 1,
        .led_model = LED_MODEL_WS2812,
        .led_pixel_format = LED_PIXEL_FORMAT_GRB,
    };
    led_strip_rmt_config_t rc = { .resolution_hz = 10 * 1000 * 1000 };
    if (led_strip_new_rmt_device(&sc, &rc, &s_strip) != ESP_OK) {
        ESP_LOGE(TAG, "LED init failed on GPIO%d", CONFIG_PS_LED_GPIO);
        return;
    }
    ESP_LOGI(TAG, "self-test on GPIO%d: red, green, blue", CONFIG_PS_LED_GPIO);
    put(40, 0, 0); vTaskDelay(pdMS_TO_TICKS(600));
    put(0, 40, 0); vTaskDelay(pdMS_TO_TICKS(600));
    put(0, 0, 40); vTaskDelay(pdMS_TO_TICKS(600));
    xTaskCreate(led_task, "led", 3072, NULL, 2, NULL);
}
