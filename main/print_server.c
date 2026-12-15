// Raw "JetDirect" print server on TCP 9100: one job per connection, bytes go
// straight to the USB printer's bulk OUT endpoint. TCP flow control gives
// backpressure: we don't recv() more until the printer has accepted the last chunk.
#include <string.h>
#include "print_server.h"
#include "usb_printer.h"
#include "lwip/sockets.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_heap_caps.h"
#include "esp_rom_crc.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"

static const char *TAG = "prnsrv";
#define PORT        9100
#define CHUNK       16384
#define USB_TIMEOUT_MS  (5 * 60 * 1000)   // printer may stall (warm-up, paper out)
#define IDLE_TIMEOUT_S  60                // client silent this long => end job

static print_stats_t s_stats;
static SemaphoreHandle_t s_stats_lock;

void print_server_get_stats(print_stats_t *out)
{
    if (!s_stats_lock) { memset(out, 0, sizeof(*out)); return; }   // not started yet
    xSemaphoreTake(s_stats_lock, portMAX_DELAY);
    *out = s_stats;
    xSemaphoreGive(s_stats_lock);
}

static void handle_job(int sock, const char *peer)
{
    uint8_t *buf = heap_caps_malloc(CHUNK, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    uint8_t rb[256];
    usb_printer_info_t info;
    usb_printer_get_info(&info);
    bool to_printer = info.connected;
    uint32_t crc = 0, total = 0;
    bool ok = true;
    int64_t t0 = esp_timer_get_time();

    xSemaphoreTake(s_stats_lock, portMAX_DELAY);
    s_stats.job_active = true;
    strlcpy(s_stats.last_client, peer, sizeof(s_stats.last_client));
    xSemaphoreGive(s_stats_lock);
    ESP_LOGI(TAG, "job from %s -> %s", peer, to_printer ? "printer" : "SINK (no printer attached)");

    while (1) {
        int n = recv(sock, buf, CHUNK, 0);
        if (n == 0) break;                         // client finished sending
        if (n < 0) { ESP_LOGW(TAG, "recv err/timeout (%d)", errno); ok = errno == EAGAIN; break; }
        crc = esp_rom_crc32_le(crc, buf, n);
        total += n;
        if (to_printer) {
            if (usb_printer_write(buf, n, USB_TIMEOUT_MS) != n) {
                ESP_LOGE(TAG, "printer write failed after %lu bytes", (unsigned long)total);
                ok = false;
                break;
            }
            size_t r;
            while ((r = usb_printer_read_back(rb, sizeof(rb))) > 0) send(sock, rb, r, 0);
        }
    }
    // Give a bidirectional printer a moment to answer any final status query.
    if (to_printer && ok) {
        vTaskDelay(pdMS_TO_TICKS(100));
        size_t r;
        while ((r = usb_printer_read_back(rb, sizeof(rb))) > 0) send(sock, rb, r, 0);
    }
    free(buf);

    uint32_t ms = (esp_timer_get_time() - t0) / 1000;
    xSemaphoreTake(s_stats_lock, portMAX_DELAY);
    s_stats.job_active = false;
    s_stats.jobs_total++;
    if (!ok) s_stats.jobs_failed++;
    s_stats.last_job_bytes = total;
    s_stats.last_job_crc32 = crc;
    s_stats.last_job_ms = ms;
    s_stats.last_job_to_printer = to_printer;
    xSemaphoreGive(s_stats_lock);
    ESP_LOGI(TAG, "job done: %lu bytes, crc32=%08lx, %lu ms (%lu KB/s) %s",
             (unsigned long)total, (unsigned long)crc, (unsigned long)ms,
             (unsigned long)(ms ? total / ms : 0), ok ? "OK" : "FAILED");
}

static void server_task(void *arg)
{
    int ls = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    int one = 1;
    setsockopt(ls, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
    struct sockaddr_in addr = { .sin_family = AF_INET, .sin_port = htons(PORT), .sin_addr.s_addr = htonl(INADDR_ANY) };
    bind(ls, (struct sockaddr *)&addr, sizeof(addr));
    listen(ls, 4);   // further clients queue in the backlog while a job prints
    ESP_LOGI(TAG, "listening on tcp/%d", PORT);

    while (1) {
        struct sockaddr_in peer;
        socklen_t pl = sizeof(peer);
        int s = accept(ls, (struct sockaddr *)&peer, &pl);
        if (s < 0) continue;
        struct timeval tv = { .tv_sec = IDLE_TIMEOUT_S };
        setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
        setsockopt(s, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
        char p[48];
        inet_ntoa_r(peer.sin_addr, p, sizeof(p));
        handle_job(s, p);
        shutdown(s, SHUT_RDWR);
        close(s);
    }
}

void print_server_start(void)
{
    s_stats_lock = xSemaphoreCreateMutex();
    xTaskCreatePinnedToCore(server_task, "prnsrv", 6144, NULL, 5, NULL, 1);
}
