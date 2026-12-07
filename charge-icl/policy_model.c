/*
 * DELE RX charge ICL v1.6 -- executable host-side policy prototype.
 * No kernel integration, hardware writes, or charging-mode changes.
 * Values are mA. Caller supplies the unmodified Samsung ICL decision and
 * establishes conventional 5 V wired operation. Unknown is ineligible.
 */
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>

static const int profiles[] = {0, 900, 1000, 1200, 1500, 1800, 2000, 2500};

static bool rx_icl_profile_valid(int ma)
{
    unsigned int i;
    for (i = 0; i < sizeof(profiles) / sizeof(profiles[0]); ++i)
        if (profiles[i] == ma)
            return true;
    return false;
}

/* Stock/error/unknown contexts are unchanged. An invalid requested profile
 * is rejected without returning an output to be applied by the caller.
 * This is a ceiling, not a request to draw a minimum amount of current.
 */
static int rx_icl_policy(int stock_ma, int profile_ma, bool eligible,
                         int *effective_ma)
{
    if (!effective_ma || !rx_icl_profile_valid(profile_ma))
        return -EINVAL;
    *effective_ma = stock_ma;
    if (stock_ma >= 0 && eligible && profile_ma > 0 &&
        profile_ma < stock_ma)
        *effective_ma = profile_ma;
    return 0;
}

int main(void)
{
    unsigned long checks = 0;
    int out, stock, mode;
    unsigned int i;
    for (stock = -4095; stock <= 6000; ++stock) {
        for (i = 0; i < sizeof(profiles) / sizeof(profiles[0]); ++i) {
            for (mode = 0; mode < 2; ++mode) {
                const int cap = profiles[i];
                const int expected = (mode && stock >= 0 &&
                    cap > 0 && cap < stock) ? cap : stock;
                assert(rx_icl_policy(stock, cap, mode != 0, &out) == 0);
                assert(out == expected);
                assert(out <= stock);
                if (mode && cap > 0 && stock >= 0)
                    assert(out <= cap);
                if (!mode || !cap)
                    assert(out == stock);
                ++checks;
            }
        }
    }
    for (stock = -10000; stock <= 10000; ++stock) {
        if (!rx_icl_profile_valid(stock)) {
            out = 12345;
            assert(rx_icl_policy(3000, stock, true, &out) == -EINVAL);
            assert(out == 12345);
            ++checks;
        }
    }
    assert(rx_icl_policy(INT_MAX, 2500, true, &out) == 0 && out == 2500);
    assert(rx_icl_policy(INT_MIN, 900, true, &out) == 0 && out == INT_MIN);
    assert(rx_icl_policy(100, 2500, true, &out) == 0 && out == 100);
    assert(rx_icl_policy(0, 900, true, &out) == 0 && out == 0);
    assert(rx_icl_policy(3000, 900, false, &out) == 0 && out == 3000);
    assert(rx_icl_policy(3000, 0, true, &out) == 0 && out == 3000);
    assert(rx_icl_policy(3000, 900, true, 0) == -EINVAL);
    checks += 7;
    printf("PASS: %lu host-side policy test cases\n", checks);
    puts("NO DEVICE WRITES; NO KERNEL ABI OR RUNTIME CERTIFICATION");
    return 0;
}
