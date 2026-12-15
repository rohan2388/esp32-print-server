#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

typedef struct {
    bool connected;
    uint16_t vid, pid;
    char device_id[512];     // IEEE 1284 Device ID string (without length prefix)
    bool has_in_ep;
} usb_printer_info_t;

// Start the USB host stack and the printer class driver task.
esp_err_t usb_printer_start(void);

// Snapshot of the attached printer (connected=false if none).
void usb_printer_get_info(usb_printer_info_t *out);

// Blocking write to the printer's bulk OUT endpoint.
// Returns bytes written, or -1 if the printer is gone / errored.
int usb_printer_write(const uint8_t *data, size_t len, uint32_t timeout_ms);

// Non-blocking read of data the printer sent back on bulk IN (status replies).
// Returns bytes copied (0 if none).
size_t usb_printer_read_back(uint8_t *buf, size_t len);

// GET_PORT_STATUS (bit3 = not error, bit4 = selected, bit5 = paper empty). -1 on failure.
int usb_printer_port_status(void);

// Re-fetch the IEEE 1284 Device ID.
esp_err_t usb_printer_refresh_device_id(void);

// Called (from the USB client task) after a printer is attached and its ID read,
// and after it is removed. Keep it short; it must not call usb_printer_write().
void usb_printer_set_change_cb(void (*cb)(void));
