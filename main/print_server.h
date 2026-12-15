#pragma once
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    uint32_t jobs_total;
    uint32_t jobs_failed;
    bool job_active;
    uint32_t last_job_bytes;
    uint32_t last_job_crc32;     // CRC-32 (zlib/IEEE) of last job's bytes
    uint32_t last_job_ms;
    bool last_job_to_printer;    // false = no printer attached, data discarded (test sink)
    char last_client[48];
} print_stats_t;

void print_server_start(void);
void print_server_get_stats(print_stats_t *out);
