idf_component_register(SRCS "main.c" "ieee1284.c" "status_led.c" "usb_printer.c" "print_server.c" "status_http.c"
                       INCLUDE_DIRS "."
                       REQUIRES usb esp_wifi nvs_flash esp_netif esp_http_server esp_event esp_timer)
