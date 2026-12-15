// Minimal USB Printer Class (0x07) host driver on top of the ESP-IDF usb_host library.
#include <string.h>
#include "usb_printer.h"
#include "usb/usb_host.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "freertos/stream_buffer.h"
#include "esp_log.h"

static const char *TAG = "usbprn";

#define XFER_SIZE        16384
#define READBACK_BUF     2048

#define PRN_REQ_GET_DEVICE_ID   0
#define PRN_REQ_GET_PORT_STATUS 1

static usb_host_client_handle_t s_client;
static usb_device_handle_t s_dev;
static SemaphoreHandle_t s_lock;          // protects device state + serialises OUT writes
static SemaphoreHandle_t s_out_done;
static SemaphoreHandle_t s_ctrl_done;
static usb_transfer_t *s_out_xfer, *s_in_xfer, *s_ctrl_xfer;
static StreamBufferHandle_t s_readback;

static volatile bool s_connected;
static volatile bool s_gone;              // device disconnected while open
static uint8_t s_new_dev_addr;
static volatile bool s_pending_open;
static uint8_t s_iface, s_alt, s_ep_out, s_ep_in;
static uint16_t s_mps_out, s_mps_in;
static usb_printer_info_t s_info;
static void (*s_change_cb)(void);

void usb_printer_set_change_cb(void (*cb)(void)) { s_change_cb = cb; }

static void out_cb(usb_transfer_t *t) { xSemaphoreGive(s_out_done); }
static void ctrl_cb(usb_transfer_t *t) { xSemaphoreGive(s_ctrl_done); }

static void in_cb(usb_transfer_t *t)
{
    if (t->status == USB_TRANSFER_STATUS_COMPLETED && t->actual_num_bytes > 0) {
        xStreamBufferSend(s_readback, t->data_buffer, t->actual_num_bytes, 0);
    }
    if (s_connected && !s_gone &&
        (t->status == USB_TRANSFER_STATUS_COMPLETED || t->status == USB_TRANSFER_STATUS_TIMED_OUT)) {
        t->num_bytes = s_mps_in;
        usb_host_transfer_submit(t);   // keep a read pending
    }
}

static void client_event_cb(const usb_host_client_event_msg_t *msg, void *arg)
{
    switch (msg->event) {
    case USB_HOST_CLIENT_EVENT_NEW_DEV:
        if (!s_connected) {
            s_new_dev_addr = msg->new_dev.address;
            s_pending_open = true;
        }
        break;
    case USB_HOST_CLIENT_EVENT_DEV_GONE:
        if (s_dev && msg->dev_gone.dev_hdl == s_dev) {
            ESP_LOGW(TAG, "printer disconnected");
            s_gone = true;
        }
        break;
    default:
        break;
    }
}

static esp_err_t ctrl_in(uint8_t bmRequestType, uint8_t bRequest, uint16_t wValue,
                         uint16_t wIndex, uint8_t *buf, uint16_t len, int *actual)
{
    usb_setup_packet_t *setup = (usb_setup_packet_t *)s_ctrl_xfer->data_buffer;
    setup->bmRequestType = bmRequestType;
    setup->bRequest = bRequest;
    setup->wValue = wValue;
    setup->wIndex = wIndex;
    setup->wLength = len;
    s_ctrl_xfer->num_bytes = sizeof(usb_setup_packet_t) + len;
    s_ctrl_xfer->device_handle = s_dev;
    s_ctrl_xfer->bEndpointAddress = 0;
    s_ctrl_xfer->callback = ctrl_cb;
    s_ctrl_xfer->timeout_ms = 2000;
    esp_err_t err = usb_host_transfer_submit_control(s_client, s_ctrl_xfer);
    if (err != ESP_OK) return err;
    if (xSemaphoreTake(s_ctrl_done, pdMS_TO_TICKS(3000)) != pdTRUE) return ESP_ERR_TIMEOUT;
    if (s_ctrl_xfer->status != USB_TRANSFER_STATUS_COMPLETED) return ESP_FAIL;
    int n = s_ctrl_xfer->actual_num_bytes - sizeof(usb_setup_packet_t);
    if (n < 0) n = 0;
    memcpy(buf, s_ctrl_xfer->data_buffer + sizeof(usb_setup_packet_t), n);
    *actual = n;
    return ESP_OK;
}

esp_err_t usb_printer_refresh_device_id(void)
{
    if (!s_connected) return ESP_ERR_INVALID_STATE;
    uint8_t buf[1024];
    int n = 0;
    // Class request, interface recipient. wValue = config index (0), wIndex = iface<<8 | alt.
    esp_err_t err = ctrl_in(0xA1, PRN_REQ_GET_DEVICE_ID, 0, (s_iface << 8) | s_alt, buf, sizeof(buf), &n);
    if (err != ESP_OK || n < 2) return err != ESP_OK ? err : ESP_FAIL;
    int len = (buf[0] << 8) | buf[1];          // big-endian length incl. the 2 length bytes
    if (len > n || len < 2) len = n;
    len -= 2;
    if (len >= (int)sizeof(s_info.device_id)) len = sizeof(s_info.device_id) - 1;
    memcpy(s_info.device_id, buf + 2, len);
    s_info.device_id[len] = 0;
    return ESP_OK;
}

int usb_printer_port_status(void)
{
    if (!s_connected) return -1;
    xSemaphoreTake(s_lock, portMAX_DELAY);
    uint8_t b = 0;
    int n = 0;
    esp_err_t err = ctrl_in(0xA1, PRN_REQ_GET_PORT_STATUS, 0, s_iface, &b, 1, &n);
    xSemaphoreGive(s_lock);
    return (err == ESP_OK && n == 1) ? b : -1;
}

static void close_device(void)
{
    if (!s_dev) return;
    s_connected = false;
    if (s_ep_in) usb_host_endpoint_halt(s_dev, s_ep_in), usb_host_endpoint_flush(s_dev, s_ep_in);
    usb_host_endpoint_halt(s_dev, s_ep_out);
    usb_host_endpoint_flush(s_dev, s_ep_out);
    vTaskDelay(pdMS_TO_TICKS(20));
    usb_host_interface_release(s_client, s_dev, s_iface);
    usb_host_device_close(s_client, s_dev);
    s_dev = NULL;
    s_ep_in = s_ep_out = 0;
    memset(&s_info, 0, sizeof(s_info));
    xStreamBufferReset(s_readback);
    ESP_LOGI(TAG, "device closed");
}

static void try_open(uint8_t addr)
{
    usb_device_handle_t dev;
    if (usb_host_device_open(s_client, addr, &dev) != ESP_OK) return;
    const usb_device_desc_t *dd;
    const usb_config_desc_t *cd;
    usb_host_get_device_descriptor(dev, &dd);
    usb_host_get_active_config_descriptor(dev, &cd);
    ESP_LOGI(TAG, "device %04x:%04x attached", dd->idVendor, dd->idProduct);

    // Walk descriptors: pick printer interface, prefer bidirectional (protocol 2).
    int off = 0;
    const usb_standard_desc_t *d = (const usb_standard_desc_t *)cd;
    const usb_intf_desc_t *best = NULL;
    while ((d = usb_parse_next_descriptor(d, cd->wTotalLength, &off))) {
        if (d->bDescriptorType == USB_B_DESCRIPTOR_TYPE_INTERFACE) {
            const usb_intf_desc_t *it = (const usb_intf_desc_t *)d;
            if (it->bInterfaceClass == 0x07 && it->bInterfaceSubClass == 0x01) {
                if (!best || (it->bInterfaceProtocol == 2 && best->bInterfaceProtocol != 2)) best = it;
            }
        }
    }
    if (!best) {
        ESP_LOGW(TAG, "no printer-class interface; ignoring device");
        usb_host_device_close(s_client, dev);
        return;
    }
    uint8_t ep_out = 0, ep_in = 0;
    uint16_t mps_out = 64, mps_in = 64;
    int ioff = 0;
    usb_parse_interface_descriptor(cd, best->bInterfaceNumber, best->bAlternateSetting, &ioff);
    for (int i = 0; i < best->bNumEndpoints; i++) {
        int eoff = ioff;
        const usb_ep_desc_t *ep = usb_parse_endpoint_descriptor_by_index(best, i, cd->wTotalLength, &eoff);
        if (!ep || (ep->bmAttributes & 0x03) != USB_BM_ATTRIBUTES_XFER_BULK) continue;
        if (ep->bEndpointAddress & 0x80) { ep_in = ep->bEndpointAddress; mps_in = ep->wMaxPacketSize; }
        else { ep_out = ep->bEndpointAddress; mps_out = ep->wMaxPacketSize; }
    }
    if (!ep_out) {
        ESP_LOGW(TAG, "printer interface has no bulk OUT");
        usb_host_device_close(s_client, dev);
        return;
    }
    if (usb_host_interface_claim(s_client, dev, best->bInterfaceNumber, best->bAlternateSetting) != ESP_OK) {
        ESP_LOGE(TAG, "claim failed");
        usb_host_device_close(s_client, dev);
        return;
    }
    xSemaphoreTake(s_lock, portMAX_DELAY);
    s_dev = dev;
    s_iface = best->bInterfaceNumber;
    s_alt = best->bAlternateSetting;
    s_ep_out = ep_out; s_mps_out = mps_out;
    s_ep_in = ep_in;   s_mps_in = mps_in;
    s_gone = false;
    s_info.vid = dd->idVendor;
    s_info.pid = dd->idProduct;
    s_info.has_in_ep = ep_in != 0;
    s_connected = true;
    s_info.connected = true;
    if (usb_printer_refresh_device_id() == ESP_OK)
        ESP_LOGI(TAG, "1284 ID: %s", s_info.device_id);
    else
        ESP_LOGW(TAG, "GET_DEVICE_ID failed");
    xSemaphoreGive(s_lock);
    ESP_LOGI(TAG, "printer ready: iface %d proto %d OUT 0x%02x IN 0x%02x",
             s_iface, best->bInterfaceProtocol, ep_out, ep_in);

    if (ep_in) {
        s_in_xfer->device_handle = s_dev;
        s_in_xfer->bEndpointAddress = ep_in;
        s_in_xfer->callback = in_cb;
        s_in_xfer->num_bytes = mps_in;
        s_in_xfer->timeout_ms = 0;
        usb_host_transfer_submit(s_in_xfer);
    }
    if (s_change_cb) s_change_cb();
}

int usb_printer_write(const uint8_t *data, size_t len, uint32_t timeout_ms)
{
    size_t done = 0;
    xSemaphoreTake(s_lock, portMAX_DELAY);
    while (done < len) {
        if (!s_connected || s_gone) { xSemaphoreGive(s_lock); return -1; }
        size_t n = len - done;
        if (n > XFER_SIZE) n = XFER_SIZE;
        memcpy(s_out_xfer->data_buffer, data + done, n);
        s_out_xfer->num_bytes = n;
        s_out_xfer->device_handle = s_dev;
        s_out_xfer->bEndpointAddress = s_ep_out;
        s_out_xfer->callback = out_cb;
        s_out_xfer->timeout_ms = 0;
        if (usb_host_transfer_submit(s_out_xfer) != ESP_OK) { xSemaphoreGive(s_lock); return -1; }
        // Printers can stall for a long time (warming up, out of paper): wait as long as the caller allows.
        if (xSemaphoreTake(s_out_done, pdMS_TO_TICKS(timeout_ms)) != pdTRUE) {
            usb_host_endpoint_halt(s_dev, s_ep_out);
            usb_host_endpoint_flush(s_dev, s_ep_out);
            xSemaphoreTake(s_out_done, pdMS_TO_TICKS(500));
            usb_host_endpoint_clear(s_dev, s_ep_out);
            xSemaphoreGive(s_lock);
            return -1;
        }
        if (s_out_xfer->status != USB_TRANSFER_STATUS_COMPLETED) {
            ESP_LOGE(TAG, "bulk OUT status %d", s_out_xfer->status);
            if (s_out_xfer->status == USB_TRANSFER_STATUS_STALL) usb_host_endpoint_clear(s_dev, s_ep_out);
            xSemaphoreGive(s_lock);
            return -1;
        }
        done += s_out_xfer->actual_num_bytes;
    }
    xSemaphoreGive(s_lock);
    return (int)done;
}

size_t usb_printer_read_back(uint8_t *buf, size_t len)
{
    return xStreamBufferReceive(s_readback, buf, len, 0);
}

void usb_printer_get_info(usb_printer_info_t *out)
{
    if (!s_lock) { memset(out, 0, sizeof(*out)); return; }   // not started yet
    xSemaphoreTake(s_lock, portMAX_DELAY);
    *out = s_info;
    out->connected = s_connected && !s_gone;
    xSemaphoreGive(s_lock);
}

static void host_lib_task(void *arg)
{
    while (1) {
        uint32_t flags;
        usb_host_lib_handle_events(portMAX_DELAY, &flags);
        if (flags & USB_HOST_LIB_EVENT_FLAGS_NO_CLIENTS) usb_host_device_free_all();
    }
}

static void client_task(void *arg)
{
    while (1) {
        usb_host_client_handle_events(s_client, pdMS_TO_TICKS(50));
        if (s_pending_open) {
            s_pending_open = false;
            try_open(s_new_dev_addr);
        }
        if (s_gone && s_dev) {
            xSemaphoreGive(s_out_done);     // unblock a waiting writer
            xSemaphoreTake(s_lock, portMAX_DELAY);
            close_device();
            xSemaphoreGive(s_lock);
            if (s_change_cb) s_change_cb();
        }
    }
}

esp_err_t usb_printer_start(void)
{
    s_lock = xSemaphoreCreateMutex();
    s_out_done = xSemaphoreCreateBinary();
    s_ctrl_done = xSemaphoreCreateBinary();
    s_readback = xStreamBufferCreate(READBACK_BUF, 1);

    usb_host_config_t host_cfg = { .intr_flags = ESP_INTR_FLAG_LEVEL1 };
    ESP_ERROR_CHECK(usb_host_install(&host_cfg));
    xTaskCreatePinnedToCore(host_lib_task, "usb_lib", 4096, NULL, 10, NULL, 0);

    usb_host_client_config_t cc = {
        .is_synchronous = false,
        .max_num_event_msg = 5,
        .async = { .client_event_callback = client_event_cb, .callback_arg = NULL },
    };
    ESP_ERROR_CHECK(usb_host_client_register(&cc, &s_client));
    ESP_ERROR_CHECK(usb_host_transfer_alloc(XFER_SIZE, 0, &s_out_xfer));
    ESP_ERROR_CHECK(usb_host_transfer_alloc(512, 0, &s_in_xfer));
    ESP_ERROR_CHECK(usb_host_transfer_alloc(sizeof(usb_setup_packet_t) + 1024, 0, &s_ctrl_xfer));
    xTaskCreatePinnedToCore(client_task, "usb_cli", 6144, NULL, 9, NULL, 0);
    ESP_LOGI(TAG, "USB host started; waiting for printer");
    return ESP_OK;
}
