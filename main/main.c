#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/event_groups.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "nvs_flash.h"
#include "nvs.h"
#include "mdns.h"
#include "usb_printer.h"
#include "print_server.h"
#include "ieee1284.h"
#include "status_led.h"

void status_http_start(void);

static const char *TAG = "main";
static EventGroupHandle_t s_ev;
#define GOT_IP BIT0

static void wifi_evt(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        esp_wifi_connect();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        wifi_event_sta_disconnected_t *d = data;
        ESP_LOGW(TAG, "wifi disconnected (reason %d), retrying", d->reason);
        xEventGroupClearBits(s_ev, GOT_IP);
        status_led_set(LED_WIFI_WAIT);
        vTaskDelay(pdMS_TO_TICKS(1000));
        esp_wifi_connect();
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *e = data;
        ESP_LOGI(TAG, "IP " IPSTR "  ->  http://" IPSTR "/  socket://" IPSTR ":9100",
                 IP2STR(&e->ip_info.ip), IP2STR(&e->ip_info.ip), IP2STR(&e->ip_info.ip));
        xEventGroupSetBits(s_ev, GOT_IP);
        status_led_set(LED_READY_NO_PRN);   // LED task refines this from printer/job state
    }
}

static void wifi_start(void)
{
    s_ev = xEventGroupCreate();
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_t *nif = esp_netif_create_default_wifi_sta();
    esp_netif_set_hostname(nif, CONFIG_PS_HOSTNAME);
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, wifi_evt, NULL);
    esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, wifi_evt, NULL);
    wifi_config_t wc = { 0 };
    // Credentials written by ./update-wifi (NVS namespace "pscfg") win over the build-time ones.
    const char *src = "build config";
    strlcpy((char *)wc.sta.ssid, CONFIG_PS_WIFI_SSID, sizeof(wc.sta.ssid));
    strlcpy((char *)wc.sta.password, CONFIG_PS_WIFI_PASSWORD, sizeof(wc.sta.password));
    nvs_handle_t h;
    if (nvs_open("pscfg", NVS_READONLY, &h) == ESP_OK) {
        char ssid[33] = "", pass[65] = "";
        size_t ls = sizeof(ssid), lp = sizeof(pass);
        if (nvs_get_str(h, "ssid", ssid, &ls) == ESP_OK && ssid[0]) {
            if (nvs_get_str(h, "pass", pass, &lp) != ESP_OK) pass[0] = 0;
            memcpy(wc.sta.ssid, ssid, sizeof(wc.sta.ssid));
            memcpy(wc.sta.password, pass, sizeof(wc.sta.password));
            src = "update-wifi (NVS)";
        }
        nvs_close(h);
    }
    ESP_LOGI(TAG, "wifi: SSID \"%.32s\" from %s", (char *)wc.sta.ssid, src);
    // Empty password = open network; otherwise require WPA2 or better.
    wc.sta.threshold.authmode = wc.sta.password[0] ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;
    wc.sta.pmf_cfg.capable = true;
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &wc));
    ESP_ERROR_CHECK(esp_wifi_start());
    esp_wifi_set_ps(WIFI_PS_NONE);   // lower latency, better throughput
}

#define SVC_PDL "_pdl-datastream"

// (Re)publish the Bonjour/DNS-SD record so the network sees the attached printer's
// make and model (TXT keys from the Bonjour Printing spec 1.2: ty, product, usb_*).
static void mdns_announce_printer(void)
{
    usb_printer_info_t pi;
    usb_printer_get_info(&pi);
    const char *id = pi.connected ? pi.device_id : "";
    if (!pi.connected && CONFIG_PS_FAKE_1284_ID[0]) id = CONFIG_PS_FAKE_1284_ID;   // test only

    ieee1284_summary_t s;
    ieee1284_summarize(id, &s);
    char product[110];
    snprintf(product, sizeof(product), "(%.100s)", s.mdl[0] ? s.mdl : "unknown");
    const char *attached = id[0] ? "yes" : "no";

    mdns_txt_item_t txt[] = {
        { "txtvers", "1" },
        { "qtotal", "1" },
        { "ty", s.mdl[0] || s.mfg[0] ? s.name : "ESP32 Print Server (no printer)" },
        { "product", product },
        { "usb_MFG", s.mfg },
        { "usb_MDL", s.mdl },
        { "usb_CMD", s.cmd },
        { "pdl", "application/octet-stream" },
        { "note", "ESP32-S3 USB print server" },
        { "printer", attached },
    };
    mdns_service_instance_name_set(SVC_PDL, "_tcp", s.name);
    mdns_service_txt_set(SVC_PDL, "_tcp", txt, sizeof(txt) / sizeof(txt[0]));
    ESP_LOGI(TAG, "mDNS: announcing \"%s\" (printer attached: %s)", s.name, attached);
}

static void mdns_start(void)
{
    ESP_ERROR_CHECK(mdns_init());
    mdns_hostname_set(CONFIG_PS_HOSTNAME);
    mdns_instance_name_set("ESP32 Print Server");
    mdns_service_add("ESP32 Print Server", SVC_PDL, "_tcp", 9100, NULL, 0);
    mdns_service_add("ESP32 Print Server status", "_http", "_tcp", 80, NULL, 0);
    usb_printer_set_change_cb(mdns_announce_printer);
    mdns_announce_printer();
}

void app_main(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }
    status_led_start();
    usb_printer_start();
    status_led_set(LED_WIFI_WAIT);
    wifi_start();
    mdns_start();
    status_http_start();
    print_server_start();
    xEventGroupWaitBits(s_ev, GOT_IP, pdFALSE, pdTRUE, portMAX_DELAY);
    ESP_LOGI(TAG, "ready");
}
