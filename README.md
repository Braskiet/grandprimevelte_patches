# Samsung Galaxy Grand Prime VE LTE (SM-G531F, `grandprimevelte`)

Marvell PXA1908, 1 GB of RAM, kernel 3.14 (arm64) with a 32-bit system. Sources of two ROMs:

| Branch | Android |
|---|---|
| `lineage-24.0` | 17 |
| `lineage-16.0` | 9 |

## Repositories

| Repository | Path in the source tree |
|---|---|
| `android_device_samsung_grandprimevelte` | `device/samsung/grandprimevelte` |
| `android_kernel_samsung_grandprimevelte` | `kernel/samsung/grandprimevelte` |
| `proprietary_vendor_samsung_grandprimevelte` | `vendor/samsung/grandprimevelte` |
| `android_hardware_marvell` (24.0) | `hardware/marvell` |
| `android_hardware_samsung_nfc` (24.0) | `hardware/samsung/nfc` |
| `android_device_samsung_pxa1908-common` (16.0) | `device/samsung/pxa1908-common` |
| `grandprimevelte_patches` | manifests, and changes to the rest of the system |

## LineageOS 24.0 (Android 17)

```
repo init -u https://github.com/LineageOS/android.git -b lineage-24.0 --git-lfs --depth=1
mkdir -p .repo/local_manifests
curl -Lo .repo/local_manifests/grandprimevelte.xml https://raw.githubusercontent.com/Braskiet/grandprimevelte_patches/main/manifests/lineage-24.0.xml
repo sync -c
(cd external/chromium-webview/prebuilt/arm && git lfs install --local && git lfs pull)
git clone https://github.com/Braskiet/grandprimevelte_patches ../grandprimevelte_patches
../grandprimevelte_patches/apply.sh .
source build/envsetup.sh
lunch lineage_grandprimevelte-cp2a-userdebug
m systemimage bootimage
```

`git-lfs` must be installed. Without the `git lfs pull` step `webview.apk` is only a pointer and the build fails.

On a computer with 16 GB of RAM: at least 32 GB of swap, `export SOONG_GOMEMLIMIT=24GiB`,
`export ALLOW_NINJA_ENV=true JDK_JAVA_OPTIONS=-Xmx7g`.

A zip for TWRP, from `system.img` and `boot.img`. The updater comes from a 16.0 zip for this phone (build it first,
the one from Android 17 does not run in the old TWRP):

```
m simg2img brotli
python3 ../grandprimevelte_patches/tools/pack-zip.py . <lineage-16.0 zip> <new zip>
```

Own signing keys (recommended, the default ones are public): build once, then
`lineage-24.0-own-keys/make-keys.sh <source tree> <key directory>` and build again.

## LineageOS 16.0 (Android 9)

```
repo init -u https://github.com/LineageOS/android.git -b lineage-16.0 --git-lfs --depth=1
mkdir -p .repo/local_manifests
curl -Lo .repo/local_manifests/grandprimevelte.xml https://raw.githubusercontent.com/Braskiet/grandprimevelte_patches/main/manifests/lineage-16.0.xml
repo sync -c
(cd external/chromium-webview/prebuilt/arm && git lfs install --local && git lfs pull)
device/samsung/grandprimevelte/patches/apply.sh
source build/envsetup.sh
brunch grandprimevelte
```

## Another ROM

Use the device, vendor, kernel and hardware repositories of the same Android version. Rename
`lineage_grandprimevelte.mk` and the common files it inherits for that ROM, then apply the patches. They are
made against LineageOS (exact commits: `lineage-24.0/upstream-bases.txt`), so expect some conflicts elsewhere.

## Known limits (24.0)

- The 24.0 steps were tried from an empty directory on 2026-12-29 (Ubuntu 18.04) up to `system.img` and `boot.img`: the same
  list of files as in my release. That build itself was not installed on a phone. The 16.0 steps were not tried this way.
- Needs about 210 GB of disk space. With 12 GB of RAM and swap the first build took about 13 hours.
- SELinux is permissive. FM radio does not work.
- MIFARE Classic tags are detected but cannot be read.
- Patches in `system/`, `packages/modules` and `frameworks/` lower requirements for the old kernel (no eBPF, no cgroup v2).
  Do not use them for other phones.

## Credits

Many patches which let the new system run on an old kernel are by other people, see the author in each file: rigaz29,
FPSensor, Yaroslav Zviezda, Roman Stratiienko, Pierre-Hugues Husson, M1cha, Luca Stefani, Giovanni Ricca,
Dominggoes Isakh, Adrian DC.

Based on LineageOS, AOSP and the SM-G361F port: https://github.com/Lilobast and https://github.com/pxa1908-devices.
The files in the `proprietary_vendor` repository belong to Samsung, Marvell and their suppliers.
