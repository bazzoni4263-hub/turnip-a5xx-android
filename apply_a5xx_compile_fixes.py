#!/usr/bin/env python3
"""Compile fixes for the mesa-A5xx fork so it builds with the Android NDK clang.

Each fix is (file, old, new) and must match exactly once; the script fails loudly if the fork changed.
Usage: apply_a5xx_compile_fixes.py <mesa-source-dir>
"""
import sys, os

root = sys.argv[1] if len(sys.argv) > 1 else "."

FIXES = [
    # align() is a function, so this was a variable-length array with an initializer (clang: error).
    # (TU5_MAX_IMAGES * 3 rounded up to a multiple of 4) as a constant expression.
    ("src/freedreno/vulkan/tu5_compute.cc",
     "uint32_t dims[align(TU5_MAX_IMAGES * 3, 4)] = {};",
     "uint32_t dims[(TU5_MAX_IMAGES * 3 + 3) & ~3] = {};"),
]

for rel, old, new in FIXES:
    path = os.path.join(root, rel)
    s = open(path).read()
    if s.count(old) != 1:
        sys.exit(f"apply_a5xx_compile_fixes: block not found exactly once in {rel}; the fork changed - rebase this script")
    open(path, "w").write(s.replace(old, new))
    print("fixed", rel)
