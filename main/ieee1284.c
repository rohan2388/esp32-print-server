#include "ieee1284.h"
#include <string.h>
#include <strings.h>
#include <ctype.h>
#include <stdio.h>

static void copy_trim(const char *s, size_t n, char *out, size_t cap)
{
    while (n && isspace((unsigned char)*s)) s++, n--;
    while (n && isspace((unsigned char)s[n - 1])) n--;
    if (n >= cap) n = cap - 1;
    memcpy(out, s, n);
    out[n] = 0;
}

bool ieee1284_field(const char *id, const char *const keys[], char *out, size_t cap)
{
    if (cap) out[0] = 0;
    for (int k = 0; keys[k]; k++) {
        size_t kl = strlen(keys[k]);
        const char *p = id;
        while (p && *p) {
            while (*p == ';' || isspace((unsigned char)*p)) p++;
            const char *colon = strchr(p, ':');
            const char *semi = strchr(p, ';');
            if (!colon || (semi && semi < colon)) { p = semi; continue; }
            const char *ks = p;
            size_t klen = colon - ks;
            while (klen && isspace((unsigned char)ks[klen - 1])) klen--;
            const char *v = colon + 1;
            size_t vl = semi ? (size_t)(semi - v) : strlen(v);
            if (klen == kl && strncasecmp(ks, keys[k], kl) == 0) {
                copy_trim(v, vl, out, cap);
                return true;
            }
            p = semi;
        }
    }
    return false;
}

void ieee1284_summarize(const char *id, ieee1284_summary_t *o)
{
    static const char *const MFG[] = { "MFG", "MANUFACTURER", NULL };
    static const char *const MDL[] = { "MDL", "MODEL", NULL };
    static const char *const CMD[] = { "CMD", "COMMAND SET", NULL };
    memset(o, 0, sizeof(*o));
    if (!id) id = "";
    ieee1284_field(id, MFG, o->mfg, sizeof(o->mfg));
    ieee1284_field(id, MDL, o->mdl, sizeof(o->mdl));
    ieee1284_field(id, CMD, o->cmd, sizeof(o->cmd));

    size_t ml = strlen(o->mfg);
    if (!o->mfg[0] && !o->mdl[0])
        snprintf(o->name, sizeof(o->name), "ESP32 Print Server");
    else if (!o->mdl[0])
        snprintf(o->name, sizeof(o->name), "%.63s (via ESP32)", o->mfg);
    else if (!ml || strncasecmp(o->mdl, o->mfg, ml) == 0)
        snprintf(o->name, sizeof(o->name), "%.96s (via ESP32)", o->mdl);
    else
        snprintf(o->name, sizeof(o->name), "%.63s %.80s (via ESP32)", o->mfg, o->mdl);
}
