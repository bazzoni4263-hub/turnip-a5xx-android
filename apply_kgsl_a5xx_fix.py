#!/usr/bin/env python3
"""Make Turnip's KGSL loader tolerate Adreno 5xx kernels.

Old Android kernels (e.g. the msm-4.4 KGSL on a Pixel 2, Adreno 540) do not report
KGSL_PROP_UCHE_GMEM_VADDR / HIGHEST_BANK_BIT / UBWC_MODE, which were added for a6xx. Stock Turnip
aborts device load when any of them is missing. For chip 5 we fall back to the values the msm
backend and freedreno_devices.py use. Fails loudly if the source no longer matches.

Usage: apply_kgsl_a5xx_fix.py <mesa-source-dir>
"""
import sys, os

root = sys.argv[1] if len(sys.argv) > 1 else "."
path = os.path.join(root, "src/freedreno/vulkan/tu_knl_kgsl.cc")
s = open(path).read()

old1 = '''   struct kgsl_devinfo info;
   if (get_kgsl_prop(fd, KGSL_PROP_DEVICE_INFO, &info, sizeof(info)))
      goto fail;

   uint64_t gmem_iova;
   if (get_kgsl_prop(fd, KGSL_PROP_UCHE_GMEM_VADDR, &gmem_iova, sizeof(gmem_iova)))
      goto fail;

   uint32_t highest_bank_bit;
   if (get_kgsl_prop(fd, KGSL_PROP_HIGHEST_BANK_BIT, &highest_bank_bit,
                     sizeof(highest_bank_bit)))
      goto fail;

   uint32_t ubwc_version;
   if (get_kgsl_prop(fd, KGSL_PROP_UBWC_MODE, &ubwc_version,
                     sizeof(ubwc_version)))
      goto fail;
'''
new1 = '''   struct kgsl_devinfo info;
   if (get_kgsl_prop(fd, KGSL_PROP_DEVICE_INFO, &info, sizeof(info)))
      goto fail;

   /* Adreno 5xx kernels (e.g. the msm-4.4 KGSL on a Pixel 2) predate several
    * of the properties below, which were added for a6xx. Declared without an
    * initializer so the gotos above can still jump over it.
    */
   bool is_a5xx;
   is_a5xx = ((info.chip_id >> 24) & 0xff) == 5;

   uint64_t gmem_iova;
   if (get_kgsl_prop(fd, KGSL_PROP_UCHE_GMEM_VADDR, &gmem_iova, sizeof(gmem_iova))) {
      if (!is_a5xx)
         goto fail;
      gmem_iova = 0x100000; /* a5xx GMEM base, same as the msm backend */
   }

   uint32_t highest_bank_bit;
   if (get_kgsl_prop(fd, KGSL_PROP_HIGHEST_BANK_BIT, &highest_bank_bit,
                     sizeof(highest_bank_bit))) {
      if (!is_a5xx)
         goto fail;
      highest_bank_bit = 15; /* freedreno_devices.py: a530/a540 */
   }

   uint32_t ubwc_version;
   if (get_kgsl_prop(fd, KGSL_PROP_UBWC_MODE, &ubwc_version,
                     sizeof(ubwc_version))) {
      if (!is_a5xx)
         goto fail;
      ubwc_version = KGSL_UBWC_1_0;
   }
   /* The a5xx path in Turnip does not use UBWC; do not trust whatever an old
    * kernel reports here, just pick a value the switch below accepts.
    */
   if (is_a5xx)
      ubwc_version = KGSL_UBWC_1_0;
'''
old2 = '''   /* preemption is always supported on kgsl */
   device->has_preemption = true;
'''
new2 = '''   /* preemption is always supported on kgsl, but Turnip's a5xx path does not
    * emit the a6xx preemption state.
    */
   device->has_preemption = !is_a5xx;
'''
for old in (old1, old2):
    if s.count(old) != 1:
        sys.exit("apply_kgsl_a5xx_fix: expected source block not found exactly once; the fork changed - rebase this script")
s = s.replace(old1, new1).replace(old2, new2)
open(path, "w").write(s)
print("KGSL a5xx fix applied to", path)
