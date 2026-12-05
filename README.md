# Turnip a5xx build for Pixel 2 (Adreno 540)

Experimental. Nothing here has been compiled or run on a device by the author of this package.

## Build (about 15 minutes of your time, GitHub does the compiling)
1. Create a new empty GitHub repo (private is fine).
2. Upload these three things, keeping the paths:
   - `.github/workflows/build-turnip-a5xx.yml`
   - `apply_kgsl_a5xx_fix.py`
   - `apply_a5xx_compile_fixes.py`
   - `README.md` (optional)
3. Repo -> Actions -> "Build Turnip a5xx" -> Run workflow.
4. When it finishes, download the `turnip-a5xx-android` artifact (a zip containing `turnip-a5xx-<hash>.zip`).
   If it fails, open the failing step and send me the last ~60 lines of the log.

## Test 1 (do this first): does it work at all?
The zip is an AdrenoTools-style driver: `libvulkan_freedreno.so` + `meta.json`.
- Install Winlator (or Bannerlator) and import the zip as a custom GPU driver.
- Use `TU_DEBUG=sysmem` (the a5xx path renders directly to system memory) and, in Winlator, `WRAPPER_BLIT=1`.
- Start with a tiny DirectX 9 / OpenGL demo, not a game.
- If it fails, capture logs: `adb logcat | grep -i -E "tu|turnip|vulkan|freedreno|kgsl"`.

## Test 2: DroidDeck
Only worth trying after Test 1 works. DroidDeck's bundles carry two halves: `android/` (what this builds) and
`linux/` (a glibc build used by the Steam client and games). This package builds only the Android half.

## What the local patch does
`apply_kgsl_a5xx_fix.py` edits Turnip's KGSL loader (`tu_knl_kgsl.cc`). The upstream loader aborts if the
kernel lacks three properties added for a6xx; an old Pixel 2 kernel probably lacks them. For chip 5 it falls
back to the msm-backend/device-table values (GMEM base 0x100000, bank bit 15, no UBWC) and turns off
preemption. It fails loudly if the fork's source no longer matches. `kgsl-a5xx-tolerate-missing-props.patch`
is the same change as a plain diff, for reference.

## Known risks
- The fork was developed on Adreno 509 on desktop-style Linux (msm DRM), not on Adreno 540 / Android KGSL.
- Its own stress notes record GPU faults and hangs; a hang can force a phone reboot.
- Other KGSL assumptions (CPU-mapped memory, sync objects) may also fail on a 4.4 kernel. The first log tells us.
