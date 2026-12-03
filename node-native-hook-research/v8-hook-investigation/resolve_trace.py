#!/usr/bin/env python3
"""
Converts callback addresses into readable native function names

Usage:
    python3 resolve_trace.py trace.tsv <path-to-d8>
"""
import bisect
import subprocess
import sys
from collections import Counter

if len(sys.argv) != 3:
    sys.exit("usage: python3 resolve_trace.py trace.tsv <path-to-d8>")

trace, binary = sys.argv[1:3]

syms = []
hook = None

# list symbols contained in executable
for line in subprocess.check_output(["nm", "-C", binary], text=True).splitlines():
    f = line.split(None, 2)
    if len(f) == 3 and f[1] in "TtWw":
        a = int(f[0], 16)
        # save address, function name
        syms.append((a, f[2]))
        # original executable address of hook
        if f[2].startswith("v8_api_boundary_hook"):
            hook = a

if hook is None:
    sys.exit("v8_api_boundary_hook not found")

# sort symbols by address
syms.sort()
addys = [a for a, _ in syms]

"""Finds the function name based on the address"""
def name(addy):
    i = bisect.bisect_right(addys, addy) - 1
    if i < 0:
        return "?"
    # how far address is from beginning of identified function
    off = addy - syms[i][0]
    # return function name, + offset if inside function
    return syms[i][1] + (f"+{off:#x}" if off else "")

counts = Counter()
print("time_ns\ttid\tcallback")

for line in open(trace):
    parts = line.split()
    if len(parts) != 5 or not parts[3].startswith("0x"):
        continue
    t, pid, tid, ip, rdi = parts
    # calculate callback's original address
    cb = hook + (int(rdi, 16) - int(ip, 16))
    # look up callback name
    n = name(cb)
    counts[n] += 1
    print(f"{t}\t{tid}\t{n}")

print("\nhits per callback:", file=sys.stderr)
for n, c in counts.most_common():
    print(f"  {c:6d}  {n}", file=sys.stderr)
