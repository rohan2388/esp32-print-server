// Host unit test: gcc -Wall -Imain main/ieee1284.c test/test_ieee1284.c -o build/t && build/t
#include <stdio.h>
#include <string.h>
#include "ieee1284.h"

static int fails;
#define EQ(a, b) do { if (strcmp((a), (b))) { printf("FAIL %s:%d  got \"%s\" want \"%s\"\n", __FILE__, __LINE__, (a), (b)); fails++; } } while (0)

int main(void)
{
    ieee1284_summary_t s;
    // Typical Canon PIXMA G-series ID (format as reported by Canon USB printers)
    ieee1284_summarize("MFG:Canon;CMD:BJL,BJRaster3,BSCCe,IVEC,IVECPLI;SOJ:TXT01;MDL:G2030 series;CLS:PRINTER;DES:Canon G2030 series;VER:1.000;STA:10;FSI:03;HRI:0;MSI:A4,LGL,LTR;PDR:4;", &s);
    EQ(s.mfg, "Canon"); EQ(s.mdl, "G2030 series"); EQ(s.cmd, "BJL,BJRaster3,BSCCe,IVEC,IVECPLI");
    EQ(s.name, "Canon G2030 series (via ESP32)");

    // Long key names, spaces, model already containing the maker
    ieee1284_summarize("MANUFACTURER:HP ; COMMAND SET: PCL,PJL,POSTSCRIPT ;MODEL:HP LaserJet P1005;", &s);
    EQ(s.mfg, "HP"); EQ(s.mdl, "HP LaserJet P1005"); EQ(s.cmd, "PCL,PJL,POSTSCRIPT");
    EQ(s.name, "HP LaserJet P1005 (via ESP32)");

    // Case-insensitive keys, no trailing semicolon
    ieee1284_summarize("mfg:EPSON;mdl:L3150 Series", &s);
    EQ(s.name, "EPSON L3150 Series (via ESP32)");

    // Empty / garbage
    ieee1284_summarize("", &s);  EQ(s.name, "ESP32 Print Server"); EQ(s.mdl, "");
    ieee1284_summarize(NULL, &s); EQ(s.name, "ESP32 Print Server");
    ieee1284_summarize(";;nocolon;;:empty;", &s); EQ(s.name, "ESP32 Print Server");
    ieee1284_summarize("MFG:Zebra;", &s); EQ(s.name, "Zebra (via ESP32)");

    // Truncation: CMD longer than the buffer stays NUL-terminated
    char big[600] = "MFG:X;MDL:Y;CMD:";
    for (int i = 0; i < 50; i++) strcat(big, "ABCDEFGHIJ");
    ieee1284_summarize(big, &s);
    if (strlen(s.cmd) != sizeof(s.cmd) - 1) { printf("FAIL truncation len %zu\n", strlen(s.cmd)); fails++; }

    printf(fails ? "%d FAILED\n" : "all ieee1284 tests passed\n", fails);
    return fails != 0;
}
