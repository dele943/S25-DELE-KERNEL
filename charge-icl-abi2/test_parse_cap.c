/* Userspace-only input validation; no hardware access. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "dele_icl_policy.h"

static void rejected(const char *buf, size_t len)
{
    int cap = 12345;
    assert(!dele_icl_parse_cap(buf, len, &cap));
    assert(cap == 12345);
}

int main(void)
{
    char buf[16];
    const char *bad[] = {"", "\n", "00", "0900", "+900", "-0", "-900",
        " 900", "900 ", "900\r\n", "900\n\n", "900x", "0x384", "99999",
        "2147483647", "2147483648", "4294967296"};
    const char raw[] = {'9', '0', '0'};
    const char nul[] = {'9', '0', '0', '\0', '\n'};
    int cap = -1;
    unsigned int tests = 0;

    for (int n = 0; n <= 9999; ++n) {
        for (int lf = 0; lf <= 1; ++lf) {
            int len = snprintf(buf, sizeof(buf), lf ? "%d\n" : "%d", n);
            cap = -1;
            assert(dele_icl_parse_cap(buf, (size_t)len, &cap) == dele_icl_valid_cap(n));
            assert(cap == (dele_icl_valid_cap(n) ? n : -1));
            ++tests;
        }
    }
    for (size_t i = 0; i < sizeof(bad) / sizeof(bad[0]); ++i) {
        rejected(bad[i], strlen(bad[i]));
        ++tests;
    }
    rejected(nul, sizeof(nul));
    rejected(raw, 0);
    rejected(raw, (size_t)-1);
    rejected(NULL, 3);
    assert(!dele_icl_parse_cap(raw, sizeof(raw), NULL));
    assert(dele_icl_parse_cap(raw, sizeof(raw), &cap) && cap == 900);
    tests += 6;
    printf("PASS: %u strict decimal/allowlist parser cases\n", tests);
    return 0;
}
