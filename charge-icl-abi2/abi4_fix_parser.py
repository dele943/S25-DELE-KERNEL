#!/usr/bin/env python3
"""Apply a narrow ABI4 source overlay to the verified ABI2 archive."""
from pathlib import Path
import argparse

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("source", type=Path)
a = p.parse_args()
root = a.source.resolve()
policy_path = root / "dele_icl_policy.h"
patch_path = root / "apply_driver_patch.py"
policy = policy_path.read_text()
patch = patch_path.read_text()

def replace_once(text, old, new, label):
    if text.count(old) != 1:
        raise SystemExit(f"STOP: {label}: source anchor is not unique; no files written")
    return text.replace(old, new, 1)

parser = r'''/* Strict sysfs decimal grammar: canonical mA value, optional final LF.
 * No external conversion symbol; validate count before reading any byte.
 * Leave the caller's value unchanged on malformed or unsupported input.
 */
static inline int dele_icl_parse_cap(const char *buf, size_t count, int *cap)
{
    size_t i;
    int value = 0;

    if (!buf || !cap || !count || count > 5)
        return 0;
    if (buf[count - 1] == '\n')
        --count;
    if (!count || count > 4 || (count > 1 && buf[0] == '0'))
        return 0;
    for (i = 0; i < count; ++i) {
        if (buf[i] < '0' || buf[i] > '9')
            return 0;
        value = value * 10 + (buf[i] - '0');
    }
    if (!dele_icl_valid_cap(value))
        return 0;
    *cap = value;
    return 1;
}
'''
policy = replace_once(policy, '\n#endif\n', '\n' + parser + '#endif\n', 'policy guard')
policy = replace_once(policy, '#define DELE_ICL_POLICY_H\n', '#define DELE_ICL_POLICY_H\n#ifdef __KERNEL__\n#include <linux/types.h>\n#else\n#include <stddef.h>\n#endif\n', 'policy includes')
patch = replace_once(patch, r'#include "sec_battery_sysfs.h"\n#include "sec_battery_vote.h"', r'#include "sec_battery_sysfs.h"\n#include "sec_battery_vote.h"\n#include "dele_icl_policy.h"', 'sysfs include')
patch = replace_once(patch, '        ret = kstrtoint(buf, 10, &x);\n        if (ret < 0)\n            return ret;', '        if (!dele_icl_parse_cap(buf, count, &x))\n            return -EINVAL;', 'sysfs parser')
if 'kstrtoint(buf, 10, &x)' in patch or patch.count('dele_icl_parse_cap(buf, count, &x)') != 1:
    raise SystemExit('STOP: unexpected parser call; no files written')
compile(patch, str(patch_path), 'exec')
policy_path.write_text(policy)
patch_path.write_text(patch)
print('ABI4 overlay: bounded decimal parser; ICL allowlist, vote policy and hardware limits unchanged.')
