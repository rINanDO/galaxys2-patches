First release of LineageOS 20.0 (Android 13) for the Samsung Galaxy S2
(GT-I9100). It is maintained next to the LineageOS 24.0 builds: the
fixes found on 24.0 are ported back where 20.0 has the same problem.

> **Note:** install this build by hand in TWRP. It is the first one that
> asks this repository for updates; from here on, new 20.0 builds show
> up in Settings → System → System updates.

### What works

- Display, touchscreen and hardware keys, with SELinux enforcing
- Wi-Fi, also with the screen off and reconnecting on its own
- Phone calls, SMS and mobile data (GSM/EDGE)
- Camera preview and video recording up to 1080p with sound, in
  Open Camera
- Hardware video playback up to 1080p, shown on the display's overlays,
  also in landscape; Widevine (L3) for ExoPlayer apps
- GPS, with assisted GPS
- Auto-rotate and the other sensors
- Root with Magisk, installed from TWRP with the zips of this release
- OTA updates through the Updater, installed by TWRP

### What the port does

- Android 13 runs on the phone's 3.0 kernel: backports and fallbacks for
  memfd, BPF, cgroup v1 and ION, and kernel fixes for USB, cgroups and
  the display.
- The old camera, RIL, GPS, audio and sensor blobs work through
  compatibility fixes in bionic, the framework and the HALs.
- Memory for 1 GB of RAM: 27 MB less reserved by the kernel, zram on both
  cores, cached apps trimmed early, and less allocator churn in
  SurfaceFlinger. About 420-450 MB is available after boot, more than on
  LineageOS 24.0.
- Smoother use: video, the notification shade and full-screen layers go
  to the display's hardware overlays instead of the GPU, and the
  accelerometer only runs as fast as apps ask.
- Media fixes: no freeze after a rotation in video apps, no short audio
  in recordings made while the CPU is busy, and no lost sound after a
  short notification.

### Known issues

- NPO Start closes at startup: its license check (PairIP) needs Play
  services, which this build doesn't have.
- A ROM update can turn Magisk off; flash the installer zip again.

All fixes and patches are described in the
[README](https://github.com/rINanDO/galaxys2-patches/blob/main/LOS-20.0/README.md).
