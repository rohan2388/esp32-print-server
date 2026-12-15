#pragma once
#include <stddef.h>
#include <stdbool.h>

// Look up a field in an IEEE 1284 Device ID ("KEY:value;KEY:value;...").
// Keys match case-insensitively; aliases such as MFG/MANUFACTURER are tried in order.
// Returns true and copies the trimmed value (truncated to cap-1) if found.
bool ieee1284_field(const char *id, const char *const keys[], char *out, size_t cap);

typedef struct {
    char mfg[64];
    char mdl[96];
    char cmd[200];
    char name[160];   // "Canon G2030 series (via ESP32)"
} ieee1284_summary_t;

// Fill mfg/mdl/cmd and a display name. Missing fields become "".
// If MDL already starts with MFG (e.g. "Canon G2030"), the name doesn't repeat it.
void ieee1284_summarize(const char *id, ieee1284_summary_t *out);
