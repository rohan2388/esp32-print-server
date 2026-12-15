// Tiny status web UI: GET / (HTML) and GET /status (JSON).
#include <stdio.h>
#include <string.h>
#include "esp_http_server.h"
#include "esp_timer.h"
#include "esp_system.h"
#include "usb_printer.h"
#include "print_server.h"
#include "status_led.h"
#include <stdlib.h>

static void json_escape(const char *in, char *out, size_t cap)
{
    size_t o = 0;
    for (; *in && o + 7 < cap; in++) {
        unsigned char c = *in;
        if (c == '"' || c == '\\') { out[o++] = '\\'; out[o++] = c; }
        else if (c < 0x20) o += snprintf(out + o, cap - o, "\\u%04x", c);
        else out[o++] = c;
    }
    out[o] = 0;
}

static esp_err_t status_get(httpd_req_t *req)
{
    usb_printer_info_t pi;
    print_stats_t st;
    usb_printer_get_info(&pi);
    print_server_get_stats(&st);
    int ps = pi.connected ? usb_printer_port_status() : -1;
    char id[600];
    json_escape(pi.device_id, id, sizeof(id));
    char *out = malloc(1536);
    snprintf(out, 1536,
        "{\"uptime_s\":%lld,\"free_heap\":%lu,\"led\":\"%s\","
        "\"printer\":{\"connected\":%s,\"vid\":\"%04x\",\"pid\":\"%04x\",\"device_id\":\"%s\","
        "\"bidirectional\":%s,\"port_status\":%d,\"paper_empty\":%s,\"error\":%s},"
        "\"jobs\":{\"total\":%lu,\"failed\":%lu,\"active\":%s,\"last_bytes\":%lu,"
        "\"last_crc32\":\"%08lx\",\"last_ms\":%lu,\"last_to_printer\":%s,\"last_client\":\"%s\"}}",
        esp_timer_get_time() / 1000000, (unsigned long)esp_get_free_heap_size(), status_led_describe(),
        pi.connected ? "true" : "false", pi.vid, pi.pid, id,
        pi.has_in_ep ? "true" : "false", ps,
        (ps >= 0 && (ps & 0x20)) ? "true" : "false",
        (ps >= 0 && !(ps & 0x08)) ? "true" : "false",
        (unsigned long)st.jobs_total, (unsigned long)st.jobs_failed, st.job_active ? "true" : "false",
        (unsigned long)st.last_job_bytes, (unsigned long)st.last_job_crc32, (unsigned long)st.last_job_ms,
        st.last_job_to_printer ? "true" : "false", st.last_client);
    httpd_resp_set_type(req, "application/json");
    httpd_resp_sendstr(req, out);
    free(out);
    return ESP_OK;
}

static const char INDEX[] =
"<!doctype html><meta name=viewport content='width=device-width'><title>ESP32 Print Server</title>"
"<style>body{font:15px system-ui;max-width:640px;margin:2em auto;padding:0 1em}pre{background:#f4f4f4;padding:1em;white-space:pre-wrap}</style>"
"<h1>ESP32 Print Server</h1><p>Raw printing on <b>tcp/9100</b>. Add as <code>socket://&lt;this-ip&gt;:9100</code>.</p>"
"<pre id=s>loading…</pre><script>async function u(){try{s.textContent=JSON.stringify(await(await fetch('/status')).json(),null,2)}catch(e){}}"
"u();setInterval(u,2000)</script>";

static esp_err_t index_get(httpd_req_t *req)
{
    httpd_resp_set_type(req, "text/html");
    return httpd_resp_send(req, INDEX, sizeof(INDEX) - 1);
}

// GET /led?r=0-255&g=..&b=..&s=seconds   (s=0 or /led alone: back to automatic status)
static esp_err_t led_get(httpd_req_t *req)
{
    char q[64] = "", v[8];
    int r = 0, g = 0, b = 0, sec = 0;
    if (httpd_req_get_url_query_str(req, q, sizeof(q)) == ESP_OK) {
        if (httpd_query_key_value(q, "r", v, sizeof(v)) == ESP_OK) r = atoi(v);
        if (httpd_query_key_value(q, "g", v, sizeof(v)) == ESP_OK) g = atoi(v);
        if (httpd_query_key_value(q, "b", v, sizeof(v)) == ESP_OK) b = atoi(v);
        if (httpd_query_key_value(q, "s", v, sizeof(v)) == ESP_OK) sec = atoi(v);
    }
#define CL(x) ((x) < 0 ? 0 : (x) > 255 ? 255 : (x))
    r = CL(r); g = CL(g); b = CL(b);
    if (sec < 0) sec = 0;
    if (sec > 3600) sec = 3600;
    status_led_set_rgb(r, g, b, sec);
    char out[96];
    snprintf(out, sizeof(out), "{\"r\":%d,\"g\":%d,\"b\":%d,\"seconds\":%d}", r, g, b, sec);
    httpd_resp_set_type(req, "application/json");
    return httpd_resp_sendstr(req, out);
}

void status_http_start(void)
{
    httpd_handle_t h;
    httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
    cfg.stack_size = 8192;
    if (httpd_start(&h, &cfg) != ESP_OK) return;
    httpd_uri_t a = { .uri = "/", .method = HTTP_GET, .handler = index_get };
    httpd_uri_t b = { .uri = "/status", .method = HTTP_GET, .handler = status_get };
    httpd_register_uri_handler(h, &a);
    httpd_register_uri_handler(h, &b);
    httpd_uri_t c = { .uri = "/led", .method = HTTP_GET, .handler = led_get };
    httpd_register_uri_handler(h, &c);
}
