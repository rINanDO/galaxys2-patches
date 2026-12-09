# LineageOS 20.0/Android 13 patches for Galaxy S2 (i9100)

These instructions assume that:

- the LineageOS 20.0 sources live (or will live) in `~/android/system`
  (see <https://github.com/LineageOS/android/tree/lineage-20.0>)
- this repository is cloned in `~/android/system/patches/galaxys2-patches`
- `git`, `git-lfs`, `repo` and `xmllint` are installed, plus the usual
  LineageOS build dependencies

All scripts accept the source root as their last argument and default to the
current directory. Run them directly (`./setup.sh`); sourcing them
(`. setup.sh`) also works.

## Quick start: set up everything

```bash
cd ~/android/system
patches/galaxys2-patches/LOS-20.0/setup.sh
```

`setup.sh` does the whole job and can be re-run at any time:

1. `repo init -b lineage-20.0 --git-lfs` if the directory isn't a checkout yet
2. `cleanup.sh`: removes local manifests of other devices (and an old
   `roomservice.xml`) and drops any previously applied patches (i9100's or
   another device's)
3. installs `galaxys2-20.0.xml` into `.repo/local_manifests/`
4. `repo sync -d --force-sync`
5. `apply.sh`

Options: `-y` (don't ask for confirmation), `--force` (see
[Cleaning up](#cleaning-up)), `-j N` (parallel sync jobs).

## Build the ROM

```bash
cd ~/android/system
. build/envsetup.sh
brunch i9100
```

Your build will be put (after many hours) in:

`~/android/system/out/target/product/i9100`

## Publishing a build as an OTA update

The Updater app in Settings → System → System updates reads its list of
builds from `ota/i9100.json` in this repository (the
`lineage.updater.uri` property in `device/samsung/i9100`). It offers a
build when its `romtype` matches the installed one (`UNOFFICIAL`), its
`version` is `20.0` and its `datetime` is newer than the installed
build's `ro.build.date.utc`. It downloads the zip and reboots into
recovery, which installs it.

To publish a build, add its changelog entry to this README first, then:

```bash
patches/galaxys2-patches/LOS-20.0/ota/publish-ota.py \
    out/target/product/i9100/lineage-20.0-<date>-UNOFFICIAL-i9100.zip
```

The script creates the GitHub release `lineage-20.0-<date>` and uploads
the zip, the Magisk installer and uninstaller zips (built with
`make-magisk-zips.sh` of `galaxys2-common`), and the TWRP tar and the
partition table (PIT) from `recoveries/` of the source tree. These are the
same files as on the LOS-24.0 releases: both versions use the same TWRP
and partition layout. The release notes list the changelog entries of all builds
since the previous release, grouped by topic (the text before the first
colon of each entry, like `Kernel`), followed by an install note and the
zip's sha256. A file `ota/notes/<date>.md` replaces the list for that
release; the first release uses `ota/notes/first.md`, a summary of the
whole port. The script then adds the build to `ota/i9100.json` and commits
and pushes that file. A second build of the same day replaces the zip in
its release. It refuses a zip whose build date doesn't match its name:
the older zip names in `out/` are hard links to the newest build.
`--dry-run` shows what it would do. It takes the GitHub token from git's
credential store.

LineageOS 20.0 and 24.0 are kept apart:

- Each version has its own build list (`LOS-20.0/ota/i9100.json`,
  `LOS-24.0/ota/i9100.json`) and its own release tags
  (`lineage-20.0-<date>`, `lineage-24.0-<date>`). The 20.0 list uses the
  format of the 20.0 Updater (`{"response": [...]}`), so a 24.0 build
  can't show up in it.
- "Recent changes" in the 20.0 Updater opens the [Changelog](#changelog)
  of this README (an overlay in `device/samsung/i9100`), not the GitHub
  releases page, which lists the builds of both versions.
- 20.0 releases are created with `make_latest=false`, so GitHub's
  "Latest release" stays the newest 24.0 build.

Notes:

- Builds without the `lineage.updater.uri` property ask LineageOS's own
  server, which no longer serves 20.0 or the i9100. The first build with
  it has to be installed by hand.
- The update is installed by TWRP (see `bootable_recovery` 0001 below).
- A ROM update can turn Magisk off (see "Root with Magisk"); flash the
  installer zip again after the update.

## Cleaning up

To return the tree to plain LineageOS 20.0, without any local manifest or
patches:

```bash
cd ~/android/system
patches/galaxys2-patches/LOS-20.0/cleanup.sh
```

This works on the whole tree, whichever device it was set up for. It lists
what it is going to do and asks before doing it:

- local manifests are moved to `.repo/local_manifests.backup/<date>/`
- unfinished `git am`/rebase/cherry-pick operations are aborted
- local commits (applied patches) are dropped and every project is synced to
  its manifest revision; add `--fetch` to also fetch updates from the network

It refuses to continue when a project has uncommitted changes, or when a
device repo has commits that aren't pushed to any remote. Commit/push or stash
that work first, or pass `--force` to throw it away.

## Applying or reverting only the patches

When the local manifest is already installed and synced:

```bash
cd ~/android/system
patches/galaxys2-patches/LOS-20.0/apply.sh
patches/galaxys2-patches/LOS-20.0/revert.sh
```

A repo whose patches don't apply is left in the middle of `git am` so it can
be resolved by hand; the output points at a log with the details. `revert.sh`
aborts that and resets the patched repos with `repo sync`.

## Maintaining the patch set

- The patched repositories are listed once, in `common.sh` (`PATCHED_REPOS`).
  To track a new repo, add a line there and put its `git format-patch` output
  in the matching directory, named after the repo path (`frameworks_av` for
  `frameworks/av`).
- `packages_modules_Permission` is not applied: its 0002 reverts 0001.
- Device, kernel, toolchain, hardware and vendor repos are forks listed in
  `galaxys2-20.0.xml`, all on their `lineage-20.0` branch.

## What the patches address

The Galaxy S2 is a legacy device: a Linux 3.0 kernel, no Treble, and 2011
blobs. LineageOS 20.0 has dropped much of the compatibility code they depend
on, so most patches bring that code back or make Android cope without a
kernel feature. Grouped by the problem they solve:

- **No eBPF in the kernel** (`system_bpf`, `system_netd` 0001,
  `frameworks_libs_net`, `packages_modules_Connectivity`,
  `packages_modules_NetworkStack`): with `ro.kernel.ebpf.supported=false`
  the bpfloader, netd, the BPF maps, traffic stats and the network stack
  skip or only log their eBPF setup instead of aborting, and NetworkStack
  doesn't parse netlink events it can't get from this kernel.
- **Mobile data with the Samsung RIL** (`system_netd` 0002,
  `vendor_lineage` 0003): netd can force-add the kernel's directly-connected
  routes, without which IPv4 mobile data has no default route. Enable it
  with `TARGET_NEEDS_NETD_DIRECT_CONNECT_RULE := true`.
- **Old blobs in bionic** (`bionic`, `vendor_lineage` 0004):
  - per-process target SDK version override, also applied on `dlopen`, so
    old blobs get the behavior they were built for
    (`TARGET_PROCESS_SDK_VERSION_OVERRIDE`);
  - an invalid `pthread_t` passed by an old blob is logged instead of
    aborting the process.
- **memfd backport** (`art`, `external_perfetto`, `vendor_lineage` 0005):
  the kernel has a `memfd_create` backport, but ART and perfetto refuse to
  use it on a kernel older than 3.17. Set `TARGET_HAS_MEMFD_BACKPORT := true`.
- **Camera HAL v1** (`frameworks_av` 0001-0028, 0030, 0036-0042,
  `frameworks_base` 0001-0012, `system_core` 0001, `vendor_lineage` 0006,
  `hardware_lineage_interfaces` 0005): the camera blob only speaks the HAL v1
  API, which AOSP removed. libcameraservice is reverted to its Android 12
  state and HALv1 is restored in cameraserver and the framework, with the
  old recording path, the camera feature extensions, boottime timestamps,
  extra preview and recording formats, and camera-in-mediaserver support
  (`TARGET_HAS_LEGACY_CAMERA_HAL1`). The Android 13 camera changes that
  depend on HAL v3 (override to portrait, rotate and crop, readout
  timestamps, camera injection, ...) are reverted.
- **Media and codecs** (`frameworks_av` 0029, 0031-0035, 0043-0045): fixes for
  legacy OMX codecs (no crash when a codec fails to load, empty vendor
  parameters, 64-bit buffer usage, buffer leaks), plus Bluetooth SCO call
  routing and adaptive playback for legacy CAF/QCOM devices.
- **Video freezing after a surface change** (`frameworks_av` 0046, ported
  from LOS-24.0): the SEC AVC decoder aligns its port height after its
  buffers were allocated (640x360 becomes 640x368). When a player moves the
  decoder to a new surface, ACodec set the surface to that size, the
  surface dropped every buffer and the video froze while audio kept
  playing, e.g. a 360p video in NewPipe on rotation. The new surface now
  gets the size of the registered buffers.
- **Audio shorter than video in loaded recordings** (`frameworks_av`
  0047-0048, ported from LOS-24.0): the recorder looper and the audio
  encoder's codec looper run at audio priority, since they take the
  AudioSource lock that the AudioRecord callback needs. When AudioFlinger
  still drops audio because the client didn't read in time (an overrun),
  AudioSource fills the gap with silence for two seconds after the
  overrun, so the audio track stays as long as the video. A 45 s 1080p
  recording with two busy loops in the `top-app` cgroup: audio 43.3 s,
  video 43.2 s; 4.6 s of dropped audio was filled. On 20.0 the foreground
  cgroup shares one weight among all its tasks, so load outside any app
  cgroup (adb shell) still starves the recorder whatever its nice value.
- **Widevine security level** (`frameworks_av` 0049, ported from
  LOS-24.0): the legacy Widevine plugin is a drm@1.0 plugin, which has no
  session security level, and `MediaDrm.getSecurityLevel()` failed with
  `ERROR_DRM_CANNOT_HANDLE`. ExoPlayer asks for it to choose a decoder.
  For drm@1.0 plugins the framework now reports the device level from the
  plugin's `securityLevel` property: a Widevine session reports
  `SW_SECURE_CRYPTO` (L3). NPO Start can't be tested on 20.0 without Play
  services: its PairIP check (`libpairipcore.so`) kills the app at
  startup.
- **Allocator churn in SurfaceFlinger** (`frameworks_native` 0004, ported
  from LOS-24.0): native processes run with a malloc decay time of 0, so
  SurfaceFlinger's main thread gave every freed page back to the kernel
  and mapped a fresh one (mmap + prctl + munmap) about 140 times a second
  during 1080p playback. It now keeps freed memory for a second, as apps
  do: about 6 a second remain, and the main thread's CPU time went from
  10.3% to 7.4% of a core (the whole process from 16.8% to 12.9%).
- **Audio lost or video stalled after a short sound** (`galaxys2-common`,
  from LOS-24.0): the audio policy had two speaker outputs, "primary
  output" and "low_latency", and each opened the one playback pcm device.
  tinyalsa_audio drives a single output stream, so while one output was
  active (until it went to standby about 3 s after its last sound) the
  other failed with EBUSY on every write. A video started right after a
  touch or wake-up sound lost its audio or stalled on its first frame, and
  touch sounds during playback were silent. Everything now mixes in the
  primary output. The audio HAL also closes and reopens the pcm device
  after a failed write and waits as long as the buffer would have played,
  so players that follow the audio clock don't race, and it no longer
  crashes (double free of its mixer lists) when audioserver restarts.
- **Notification shade frames** (`frameworks_base` 0028-0029, ported from
  LOS-24.0): SystemUI trims the shade's graphics memory 10 s after it
  closes instead of right away, and not when it has been opened again
  by then, so reopening it doesn't rebuild everything. With seconds in
  the status bar clock, a new time of the same width only redraws the
  clock instead of relayouting the whole shade every second. Opening and
  closing the shade with seconds shown went from 33-38% to 27% janky
  frames; without seconds the change is within the noise (26-29% before,
  23-28% after). LOS-24.0's 0029 (startup timeout of a restarted
  process) isn't needed: 20.0 has no bind timeout, and its start
  timeout ends when the process attaches, within 100 ms here.
- **Audio HAL 2.0** (`frameworks_av` 0024, `hardware_interfaces`): the
  audio HAL 2.0 is brought back into libaudiohal, and the default audio
  service no longer loads the Bluetooth AIDL HAL or uses the binder
  threadpool.
- **Legacy HIDL HALs** (`hardware_lineage_interfaces` 0001-0004, 0006-0008):
  the legacy Wi-Fi HIDL HAL builds and works on Android 13 (with dynamic
  interfaces), and the Lineage power HAL 1.0 and the in-screen fingerprint
  HAL are restored.
- **Battery life extender** (`hardware_lineage_interfaces` 0009,
  `device_lineage_sepolicy`, `packages_apps_Settings`): a Lineage HAL, its
  sepolicy and a "Protect battery" toggle in Settings to stop charging
  early.
- **Binder and services that need newer kernels** (`frameworks_native`,
  `system_libhwbinder`, `system_core` 0002, 0004): `gpuservice` is
  disabled (its GPU memory accounting needs BPF), libbinder and libhwbinder
  log instead of aborting when a process shrinks its thread pool, installd
  operations have no timeout, and init no longer treats a failure to create
  a process group as fatal. This kernel has no cgroup v2, so libprocessgroup
  finds a service's processes in its memcg group (`/dev/memcg/apps`).
  Before, init killed nothing when it stopped a service, so after a
  surfaceflinger crash zygote never restarted and the screen stayed black.
- **Storage after a framework restart** (`system_vold`): vold detaches the
  old FUSE mount on `/storage/emulated` when it unmounts the volume. On this
  kernel it was left behind on top of the new one, and the adb shell and
  native daemons got "Transport endpoint is not connected" for `/sdcard`.
- **Framework tweaks for this device** (`frameworks_base` 0013-0023):
  - no warning dialogs about a vendor mismatch or an app's old target SDK;
  - the brightness slider curve for panels reporting a max brightness of
    2047 or 4095;
  - auto-rotate can use the system clock instead of the sensor timestamp,
    which is far off after deep sleep;
  - hwui reset to android-13.0.0_r13, ColorFade without the EGL crash on
    the exynos4 Mali blobs, and `ro.displaypower.colorfade=false` to turn
    ColorFade off;
  - `storage.xml` is written as text XML, which TWRP can read;
  - aggressive trimming of cached and empty apps on devices with up to 1 GB
    RAM;
  - biometric operations are cancelled when the HAL doesn't report back, and
    a `SensorPrivacyService` permission error is ignored (a hack with an
    unknown cause).
- **Package manager boot warnings** (`frameworks_base` 0024-0025): every boot
  logged about 40 "was user id 0 but is now user ... I am not changing its
  files so it will probably fail!" errors and "Failed to migrate
  com.android.sdksandbox ... (code 2)", and appended them to
  `/data/system/uiderrors.txt`. Neither was a real problem: packages with a
  shared user id get their app id only when they are attached to the shared
  user, and the SDK sandbox has no app storage to migrate. Both are no
  longer reported.
- **Camera2 recording on FIMC** (`frameworks_base` 0027, ported from
  LOS-24.0): the camera2 legacy shim renders video encoder surfaces as
  BGRA, so the SEC encoder can convert them to NV12 on FIMC1 (which can't
  read RGBA) instead of on the CPU.
- **Assisted GPS** (`frameworks_base` 0026, ported from LOS-24.0): the GNSS
  gets its reference location only from the cell info list, which this RIL
  never fills: it predates `RIL_REQUEST_GET_CELL_INFO_LIST`. Without a
  reference location the SiRF library doesn't start a SUPL session, so the
  GPS never got assistance data. When the list has no serving cell, the GSM
  or UMTS cell of the registration state is used, as Android 9 and older
  did through `getCellLocation()`. On 24.0 a cold start got a fix in about
  20 s instead of about 150 s.
- **adb over USB** (`packages_modules_adb`): adbd falls back to the old
  blocking FunctionFS code, which this kernel needs.
- **Build and kernel** (`build_make`, `vendor_lineage` 0001-0002):
  - `BOARD_NO_RECOVERY_PATCH`: no recovery patch is created. The zip only
    writes the system and KERNEL partitions, so the recovery in the RECOVERY
    partition (TWRP) is kept;
  - `BOARD_CUSTOM_KERNEL_MK`: `galaxys2-common` builds the uncompressed
    ramdisk before the kernel, which embeds it;
  - `-fuse-ld=lld` in the kernel's host CFLAGS, because Linux 3.0 links its
    host programs with CFLAGS only.
  - the build number (`ro.build.version.incremental`) and build date in
    `build.prop` are updated on every build (`build_make` 0002). Before,
    incremental builds kept the values from the last time kati ran, and the
    package manager, which names its parser cache after the build number,
    kept stale package information after a dirty flash.
- **Off-mode charger** (`system_core` 0003): the home button also wakes the
  screen.
- **Browser downloads** (`packages_apps_Jelly` 0001): a window opened by a
  script or a button (`window.open()`, a form with `target=_blank`, most
  download buttons) used to give an empty tab and no download. Jelly now
  follows the address that window loads, so the download prompt appears.
- **Browser download names and POST downloads** (`packages_apps_Jelly`
  0002): file names come from the whole `Content-Disposition` header
  (`filename*=UTF-8''...`, `inline`, unquoted names, extra parameters) or
  from `<a download="...">`, not from the URL. Downloads that answer a
  form POST are sent again as the same POST by Jelly (cookies only for a
  same-origin form) instead of a GET that the server refuses, and blob:
  and data: downloads are saved instead of dropped. These downloads go
  straight to Downloads with a message instead of a DownloadManager
  notification. The POST is sent twice (WebView's own request turns into
  the download), so a form with a one-time token can still fail, and
  forms that upload files still use GET.
- **Messaging with a new SIM** (`packages_apps_Messaging` 0001): the SIM's
  display name is still empty while a newly inserted SIM is set up, and
  Messaging crashed with a NullPointerException on the first boot with the
  SIM. It stores an empty name until the next refresh fills it in.
- **OTA updates in TWRP** (`bootable_recovery` 0001): since Android 9 the
  Updater passes the package to recovery only through the bootloader
  control block in the misc partition. TWRP's fstab for this phone has no
  `/misc`, so the phone would reboot into TWRP and install nothing.
  uncrypt's `setup-bcb` also writes the arguments to
  `/cache/recovery/command`, which TWRP reads, and `clear-bcb` removes it;
  TWRP then installs the package through the block map uncrypt makes at
  shutdown. Same patch as LOS-24.0.
- **SET_DATA_PROFILE never answered** (`frameworks_opt_telephony` 0001):
  before IRadio 1.4 (this RIL is 1.1), telephony only sends the persistent
  data profiles and makes no HAL call when none of them is persistent, but
  the request was still added to RILJ's request list, held the RIL wake
  lock until `WAKE_LOCK_TIMEOUT` and was never removed. It now completes
  right away when there is nothing to send. With the shim change for the
  other requests, no `WAKE_LOCK_TIMEOUT` is reported any more.
- **Wi-Fi reconnect with the screen off** (`packages_modules_Wifi` 0001-0002): the
  bcmdhd driver has no scheduled scan, so Android's PNO scans fail. With the
  screen off, Wi-Fi used to stop scanning after 5 failures and stay
  disconnected until the screen came on, for example after the country-code
  disconnect a minute after boot. When PNO is unsupported, Android now runs a
  normal scan while the screen is off and Wi-Fi is disconnected.
  0002 backs these scans off: the interval starts at 2 minutes and doubles
  up to 10 minutes, and starts over when the screen turns off or Wi-Fi
  disconnects. A full scan measured 4.5 s of radio time and 0.4 s of CPU,
  about 0.11 mAh, so every 2 minutes cost about 3.4 mAh an hour (5% of the
  battery a day away from a saved network); at 10 minutes it is about
  0.7 mAh an hour. The alarm is inexact, so the real gaps are about 1.75
  times longer (measured 3.5, 7 and 14 minutes), and with the screen off a
  saved network can take up to about 17 minutes to be rejoined.
- **Wi-Fi without IPv6 and lost routes** (`packages_modules_Wifi` 0003-0004,
  from LOS-24.0): 0003 adds `config_wifiDisableIpv6`, which the device
  sets. 0004: when the gateway stops answering, Wi-Fi reprovisions in
  place and registered the new network with the old routes, which went in
  just before the old address was cleared; this kernel drops every route
  of the interface with its last IPv4 address, and the new lease brought
  the same routes, so Wi-Fi stayed connected without internet. The new
  network now starts without link properties and gets its routes after
  DHCP.

## Fixes in the device and kernel repos

These live in the forks listed in `galaxys2-20.0.xml`, not in patches. They
were backported from the LOS-23.2 work after checking them on a running 20.0
phone.

### Kernel (`kernel/samsung/smdk4412`)

- **Native crash reports**: `PTRACE_GETREGSET` works on ARM, and children of
  a seizing tracer start in a trap stop. Without this, `crash_dump` aborts
  with `Check failed: 0 == stop_signal` and no tombstone is written.
- **vmalloc space**: the kernel now reserves 256 MB, and the bootloader's
  later `vmalloc=144m` can no longer shrink it. With 144 MB only about 29 MB
  was still free 8 minutes after boot, and every binder process takes about
  1 MB of it.
- **Memory reservations** (27 MB more RAM): FIMD 18 MB to 6 MB, JPEG 20 MB to
  12 MB, and no FIMC3 reservation, because those regions were not fully used.
- **Accelerometer at boot**: the k3dh driver's test class device no longer
  gets a dev_t. ueventd created `/dev/accelerometer` for it as well as for
  the real misc device, and when it won the race the accelerometer, compass
  and orientation sensors (and auto-rotate) stayed dead until a reboot.
- **s3cfb kthread worker**: a work item is no longer touched after it has
  run, because the display driver may free it by then (upstream
  `fc039483db7f`).
- **ION contiguous heap** (cherry-picked from the LOS-23.2 branch): grown
  from 34 MB to 52 MB (18 MB less RAM), so 1080p video frames fit in it and
  the composer can show 1080p video as an overlay. The media regions below
  the heap move down with it; the bootloader's logo (at `0x5ec00000`) is now
  reserved so they don't overwrite it during boot. In the 30-minute soak the
  1080p frames that missed the heap went from 78 to 0.
- **Memory cgroup removal**: removing a memcg group no longer loops forever
  when its charges can't be moved to the parent; after 20 passes without
  progress `rmdir` fails with EBUSY. Init removes a service's group after
  killing it, and with zygote's group the shutdown hung until the reboot
  watchdog fired, so `adb reboot recovery` came back up in Android.
- **Cgroup thread-group move**: moving a whole process to another cgroup
  (writing `cgroup.procs`) skips threads that are already exiting. Before,
  a thread that exited during the move made `cgroup_task_migrate` hit
  `BUG_ON` and panic the kernel; system_server's OomAdjuster does this move
  all the time.
- **USB gadget DMA**: the USB controller driver now stops an endpoint's DMA
  before it gives a cancelled request back. Before, when adbd exited or the
  USB function was switched, the host's next adb packet could be written
  into a buffer that had already been freed, which corrupted memory and
  panicked the kernel (adb's `OKAY` showed up in the crash).
- **USB function switch with adb open**: when the USB mode changes while
  adbd keeps its FunctionFS endpoints open, the function is no longer bound
  a second time (`functionfs_bind failed (-77)` and a warning on every
  switch); its strings only get new ids, so they no longer clash with the
  next function's. A failed bind no longer blocks the next one.
  The "adb offline after a USB switch" seen before came from setting
  `sys.usb.config` by hand: that turns on the MTP function without
  starting the MTP server, and the host's gvfs/libmtp kept resetting the
  unanswered device. Switching through Settings or `svc usb setFunctions`
  works, and adb comes back by itself within a few seconds.
- **ext4 symlink warning**: creating a symlink with a target longer than
  60 characters no longer logs an `inc_nlink` warning (`fs/inode.c:347`),
  dozens of times per boot. The link count is set back to 1 with
  `set_nlink()`, as in mainline; nothing on disk was ever wrong.
- **Ported from LOS-24.0** (the same Linux 3.0 bugs):
  - *Phone freezing completely (ashmem deadlock)*: ashmem copied a
    buffer's name from or to the app while holding its global lock; when
    that copy faulted while another thread of the app was in `mmap()`,
    both waited forever, and system_server and SystemUI blocked on the
    lock too. The copies now happen outside the lock.
  - *Random crashes in JIT-compiled code*: `cacheflush()` skipped the
    rest of a range at the first page that wasn't mapped yet, so the CPU
    kept running stale instructions. It now flushes page by page and maps
    each page first.
  - *Modem and Wi-Fi wakeups*: wake lock holds shorter than a second were
    rounded down to 0, so the phone could suspend before rild read an
    incoming call or SMS. A modem wakeup during suspend now aborts the
    suspend with a 500 ms wakeup event instead of keeping the phone awake
    until the HSIC link suspends again.
  - *Stalls from swapping instead of killing cached apps*: the low memory
    killer (in-kernel on 20.0) counted mapped file pages as free cache, so
    cached apps sat in zram instead of being killed. For cached apps
    mapped pages no longer count.
  - *Stalls during video playback*: with the contiguous ION heap full,
    gralloc's non-contiguous fallback asked for 1 MB and 64 KB chunks with
    reclaim, and kswapd swapped out every app. Those chunks are now only
    taken when they are free already.
  - *Apps always told memory is low*: `/proc/meminfo` has `MemAvailable`
    (backported from 3.14).
  - *Black screen after waking up*: fb0 keeps its own memory when the
    composer puts an overlay on its window.
  - *Wi-Fi without internet*: adding the default route to a network's
    table could fail with ENETUNREACH when the gateway was only reachable
    through that same table. The gateway is now looked up in the route's
    own table first.
  - *Random "Network is unreachable" for ping and UDP*: flows built on the
    stack carried a random UID, so the UID routing rules matched at
    random. They now carry the socket's UID.
  - *Apps keep dead connections*: SOCK_DESTROY is completed and enabled,
    so Connectivity closes an app's connections as soon as it loses its
    network.
  - *Long press on Menu doesn't open recent apps*: an LED command sent
    while a touch key is held made the controller report a release; it
    is now sent when the key is released.
  - *Camera*:
    - FIMC0 has 12 MB, so 720p preview gets 8 buffers instead of 3 and
      no longer stalls (7 MB less RAM).
    - Recording selects the camera input again after the composer used
      FIMC2 for video, and FIMC2 stops when the camera app is killed
      while recording.
    - Closing a FIMC that the decoder's colour conversion had open no
      longer stops the camera under the camera HAL.
    - An interrupt of a running output job goes to the output handler,
      instead of panicking in the capture handler.
    - The capture crop is applied, for digital zoom (needs camera HAL
      support), and fixed 24/25 fps are calibrated.
  - *Video stutter*: taking a bus lock never lowers the bus level, 720p
    decoding locks the bus at L0 (FIMC colour conversion runs at
    160 MHz), and `mmap()` uses the rbtree gap search from Linux 3.8
    instead of walking all VMAs. The MFC driver reports its free decoder
    memory (`IOCTL_MFC_GET_FREE_MEM`).
  - *Slow UI animations*: the Mali clock steps up at 50%/60% load instead
    of 85%/90%, and goes from 100 to 267 MHz at once. The GPU clock and
    voltage controls use the 3 real DVFS steps and are root-only.
  - *Battery*: the fuel gauge's `voltage_now` and `capacity` sysfs files no
    longer return garbage.
  - *USB keyboards and mice behind an OTG hub* work (split transactions),
    and Ctrl-Alt-Del no longer reboots the phone without syncing.

### Device (`device/samsung/galaxys2-common`, `device/samsung/i9100`)

- **Power HAL** (`power.smdk4210`): uses the pegasusq boost controls to hold
  1.2 GHz on both cores for 1 s on touch, 2 s on app launch and 2 s when the
  screen turns on. The boost is off while battery saver is active.
- **ANR timeouts** are doubled with `ro.hw_timeout_multiplier=2`.
- **Audio**: the primary output runs at 44.1 kHz, which saves resampling most
  music and video, and `audio_effects.xml` is installed in `/vendor/etc`.
- **Memory**: zram is 512 MB and uses both cores
  (`max_comp_streams=2`), and the low memory killer levels are capped at
  120 MB, so more cached apps are swapped instead of killed.
- **Reboot to recovery**: the HIDDEN partition (`mmcblk0p12`, used as
  `/misc`) is labeled `misc_block_device`. With its old
  `preload_block_device` label init could not write the bootloader message,
  so `adb reboot recovery` never reached recovery.
- **Camera app**: Open Camera (the F-Droid build) replaces Aperture.
  Aperture uses CameraX, which only allows preview + 480p recording on this
  LEGACY camera, and crashes in video mode if the camera2 shim offers
  1280x720 previews. Open Camera with the original camera API records 720p.
- **Camera HAL** (`camera.smdk4210`, ported from LOS-24.0):
  - **Preview stalls**: when the sensor stops sending frames after a mode
    change, the HAL keeps waiting instead of ending the preview thread, and
    a stop after a failed preview still frees the preview memory. Before,
    the leaked mapping kept FIMC0 open and the camera could not be opened
    again until a reboot ("Camera already in use").
  - **Recording thread**: recording frames are taken from FIMC2 in their own
    thread, with the capture time as timestamp, and the preview thread no
    longer holds the recording lock while it polls. A 1080p recording no
    longer freezes when the encoder holds every buffer, and frames are
    evenly spaced. A buffer can't be queued twice. (The 24.0 commit passes
    frames as native handles; 20.0 keeps the physical-address path.)
  - **Preview frames** are copied to the window before FIMC0 gets the buffer
    back, so the preview doesn't tear, and a frame is dropped instead of
    crashing when the window has no buffer to give.
  - **Frame rates**: fixed preview fps ranges are advertised and honoured,
    and the rear camera offers 24 fps.
  - **1080p**: the M5MO 1080p mode is only used for 1080p recording (720p is
    wider and faster); after a 1080p recording the preview restarts at
    720p, and zoom in 1080p is done by cropping in FIMC (up to 2.13x,
    `persist.vendor.camera.fimc_zoom_max`).
- **Sensors**: the sensors HAL in system_server can write the `enable` and
  `poll_delay` nodes of the gyro, light and proximity input devices
  (`sysfs_sensor` label, owned by system), so it can switch them on and set
  their rate. Before, the light sensor sent no events. The
  i9100 libsensors waits up to 3 s for the `compass_sensor` input node,
  which could appear late and leave auto-rotate dead until a reboot.
  Proximity is checked in a call: the dialer holds the proximity screen-off
  wake lock only while the call is off-hook, and the screen goes dark while
  the sensor reports near.
- **Accelerometer rate** (i9100 libsensors, ported from LOS-24.0): the
  accelerometer runs at the rate the apps ask for. The HAL never passed it
  to libakm (`batch()` did nothing, and `akm_set_delay()` was looked up
  with the wrong signature), so it always ran at about 97 Hz through
  system_server's real-time SensorService thread. With the screen on,
  auto-rotate alone now gets 14 readings a second (5 with the screen off),
  and SensorService uses 320 ms of CPU per 30 s instead of 1210 ms.
- **ION for all apps**: every `untrusted_app` domain can open
  `/dev/ion`, not only `untrusted_app_27`. Gralloc runs in the app process,
  and without ION the buffers of newer apps (and their video) came from UMP
  with no physical address, so the composer could not scan them out.
- **Mobile data** (`libsecril-shim`): data calls always ask for an IPv4
  context. Samsung's RIL cannot configure the dual-stack context the network
  grants for an `IPV4V6` APN (such as KPN `internet`): it fails with
  `pdp type is not supported`, leaves the PDP context defined so the modem
  rejects every retry until a reboot, and the framework retried several
  times a second. Checked with a simyo SIM on KPN: connected and validated
  over EDGE with one data call request per boot.
- **Voice network type** (`libsecril-shim`): the RIL leaves the voice radio
  technology empty and the shim always reported UMTS, also on a 2G cell
  (all of KPN since its 3G shutdown in 2022). It now follows the data
  registration: GSM while data is on GPRS/EDGE, UMTS on 3G. The same code
  read past the end of the RIL response and parsed the hex LAC/CID as
  decimal. Checked in Phone information: voice GSM, data EDGE; calls and
  SMS work.
- **Signal strength** (`libsecril-shim`): the RIL copies the GSM signal
  level into the CDMA fields, which telephony took as a valid CDMA signal
  and used as the primary one (Phone information showed -16 dBm for a
  -81 dBm GSM signal). The CDMA and EVDO values are now unavailable, and
  the LTE fields are only written when the response has them.
- **Call audio** (`libsecril-client`, `hardware/samsung`): audioserver
  aborted at the end of every call (`TimeCheck timeout for
  IAudioPolicyService::setPhoneState`). The proprietary libsecril-client in
  the audio HAL took a wake lock through the SystemSuspend service, which
  is not reachable on `/dev/vndbinder`, so its reader thread waited forever
  and `Disconnect_RILD()` never returned. The open-source library now
  replaces the blob in `/vendor/lib` and takes the wake lock through
  `/sys/power/wake_lock`. The call volume has 4 steps: the modem gets
  louder up to level 4 and is very quiet at levels 5 to 7, so with 7 steps
  the highest three were the quietest. Checked with calls: audio, volume,
  mute and hang-up (49 ms) work, and audioserver keeps running.
- **Unanswered RIL requests** (`libsecril-shim`): the Samsung RIL never
  answers `IMS_REGISTRATION_STATE`, `SET_INITIAL_ATTACH_APN`,
  `SET_UNSOL_CELL_INFO_LIST_RATE` and `CDMA_SET_BROADCAST_SMS_CONFIG`, so
  RILJ held its wake lock until `WAKE_LOCK_TIMEOUT` about once a minute.
  The shim answers them with `REQUEST_NOT_SUPPORTED` (no IMS, LTE, cell
  info or CDMA on this modem). See also `SET_DATA_PROFILE` under
  frameworks/opt/telephony.
- **GPS shim**: no positions in logcat, and the jitter filter compares the
  horizontal distance in metres with its thresholds (it added up raw
  degree and altitude differences).
- **GPS wakelocks and SUPL lookups** (sepolicy, ported from LOS-24.0): the
  GNSS HAL may take wakelocks (`wakelock_use`) and create UDP sockets
  (`net_domain`), so it stays awake during a fix and can look up its SUPL
  server. libnetd_client only passes a lookup to netd after a test UDP
  socket succeeds; before, the lookup fell back to bionic's local
  resolver, which was denied as well.
- **IPv4 only on Wi-Fi** (`config_wifiDisableIpv6`, needs
  `packages_modules_Wifi` 0003): the BCM4330 firmware has no Neighbor
  Discovery offload, so a router checking the phone's IPv6 addresses
  every few seconds kept waking it (25-39 %/h battery drain measured on
  23.2).

### Hardware (`hardware/samsung`)

- **Gralloc** (`gralloc.exynos4`): cloned buffer handles are shorter than
  the full handle struct, and gralloc read fields past their end. When a handle
  ended at a page boundary, surfaceflinger crashed during boot and the
  framework restarted. Those fields (backing store, producer and consumer
  usage) are removed; the getters use the handle's usage and UMP id instead.
  Cherry-picked from the LOS-23.2 branch.
- **Gralloc ION use**: only buffers the composer, FIMC or MFC can read by
  physical address (window buffers, framebuffer, video, camera) come from
  the contiguous ION carveout (52 MB, see the kernel section). Buffers the CPU reads often
  (surfaceflinger screenshots, which include every Recents thumbnail) and
  GPU-only buffers come from the non-contiguous ION heap, and so do
  scanout buffers when the carveout is full; the composer draws those
  with the GPU. Before, the launcher's Recents thumbnails alone held about
  19 MB of the carveout. In a 30-minute soak (video, rotation, Settings,
  Recents) UMP fallbacks went from 478 to 0, and the composer no longer ran
  out of overlay memory. The non-contiguous heap is still shared by fd:
  UMP-only screenshots could be freed before system_server received them.
- **Hardware composer overlays** (`hwcomposer.exynos4`): cherry-picked from
  LOS-23.2. A full-screen app goes straight to FIMD window 0, the status bar
  to its own window, and video is scaled and converted by FIMC, so less is
  composed on the Mali-400. Measured with 10 scroll pairs in Settings:
  janky frames went from about 5% (GPU only) to about 1%, and the 90th
  percentile frame time from 24 ms to 18 ms. During video playback
  surfaceflinger uses about 30% CPU instead of 39%. The properties
  `debug.hwc.app_overlay`, `debug.hwc.rgb_overlay` and
  `debug.hwc.video_overlay` (all `true` by default) turn each kind off.
  On top of the cherry-pick:
  - FIMC writes rows with a pitch of the width rounded up to 16 pixels, so
    the overlay buffers and the FIMD stride use that width too. This stops
    shearing of videos whose scaled width isn't a multiple of 16 (checked
    with a 352x640 video).
  - When ION has no memory for the overlay buffers, the composer uses the
    GPU for 60 frames instead of showing a broken window.
  - Acquire fences are closed on every path, including the client target's
    fence on frames that don't need it. Before, surfaceflinger leaked
    about 350 fences per scroll test.
  - The panel size comes from `/sys/class/graphics/fb0/modes`. The kernel
    sets fb0's size to window 0's, so after a surfaceflinger restart during
    video the display could come back as a 480x35 strip.
- **Color saturation**: the overlays can only be used when surfaceflinger
  has no color matrix. An old `persist.sys.sf.color_saturation` of 1.1
  ("Boosted" from earlier builds) forced every layer to the GPU, and this
  device has no color modes in Settings to reset it. `init.smdk4210.rc`
  now sets it back to 1.0 before surfaceflinger starts.
- **Ported from LOS-24.0**:
  - *Sync fence leak*: every layer's acquire fence is closed once the
    frame is posted, including layers left out by a skipped window (20.0
    already closed the framebuffer target and failed FIMC layers).
  - *Black screen with a tiny video*: layers narrower than 128 bytes,
    which the kernel rejects as a window, are composed on the GPU.
  - *Torn FIMC/FIMG output*: a destination buffer is only drawn into
    again after the retire fence of the frame that replaced it on screen.
  - *Flickering video with a full ION heap*: while decoder buffers
    without a physical address show up (gralloc's non-contiguous
    fallback), and for about 2 s after, the video stays on the GPU
    instead of switching between GPU and FIMC every frame.
  - *media.swcodec abort in libUMP*: a cloned buffer handle registered
    after the original was freed is imported from its ION fd again.
  - *SurfaceFlinger crash in `glGetUniformLocation`*
    (`vendor/samsung/galaxys2-common`, `libMali.so`): the blob compared
    uniform names past the end of a shorter stored name. The blob is
    patched; `fix-libMali-memcmp.py` there makes it from the original.
  - *GNSS wakelocks*: the GNSS service used `/dev/vndbinder` as its
    default binder, so libpower couldn't find `ISystemSuspend` and the HAL
    got no wakelocks during a fix. It stays on `/dev/binder` now; the
    legacy GPS library doesn't use binder.
  - *Video decoding on the CPU*: the OMX decoders convert their NV12T
    output into the gralloc buffer on FIMC1 (`BOARD_USE_CSC_FIMC`) instead
    of with NEON: the physical address lookup of the gralloc buffer, the
    destination for libfimc and the tiled formats were fixed. FIMC1,
    because the rear camera captures on FIMC0. A 1080p H.264 clip now
    takes media.codec about 13% of the CPU.
  - *Encoder colour conversion*: BGRA surface input (camera2 legacy shim)
    is converted to NV12 on FIMC1, with NEON as the fallback.
  - *Second 1080p decoder fails after start*: the H.264 decoder checks the
    free MFC memory (kernel `IOCTL_MFC_GET_FREE_MEM`) when it is
    configured, so Android can reclaim a decoder from a background app or
    the app can fall back to the software decoder.
  - *Landscape video on the GPU*: decoder output with a plain 90, 180 or
    270 degree transform is rotated by the FIMC2 output rotator instead of
    being left to the GPU. The camera preview (NV21/YV12) isn't rotated on
    FIMC, since the camera HAL records on FIMC2. 20.0 also takes the
    scan-out pitch from the rotated width. A 1080p clip in landscape:
    Mali 40% busy -> idle, surfaceflinger CPU about 20% lower.
    `debug.hwc.video_rotation=0` turns it off.
  - *Full-screen layers above the bottom one* (the notification shade, a
    WebView page above its video) are scanned out on a blending FIMD
    window instead of being copied into the framebuffer target by the GPU.
    `debug.hwc.upper_overlay=0` and `debug.hwc.app_over_video=0` turn them
    off.

### WebView

`galaxys2-20.0.xml` pins the WebView prebuilt to 145
(`f547731aef7f92fed845d822d9fec66ddad04cd3`). Newer versions need GLES 3 and
lose GPU rendering on the Mali-400. 145 gets no more security updates.

WebView 156 was measured on the phone against 145 (Jelly, local test pages,
3 runs each):

| Test | 145 | 156 |
|---|---|---|
| Scrolling a long page | 57-58 fps | 8-11 fps |
| CSS animation (40 shadowed boxes) | 40-42 fps | 7 fps |
| Canvas 2D (300 circles per frame) | 21-23 fps | 15-22 fps |
| WebGL | yes (Mali-400) | no |

156 logs `GLES3 is unsupported and ES version fallback is disabled`:
Chromium hard-codes `allow_es_version_fallback = false` with no switch or
feature flag, so it can't create a GL context, blocklists the GPU and
rasterizes everything in software. A newer WebView can't be made usable
with flags, so the pin stays at 145.

## Memory use

Idle memory compared with LOS-24.0. Measured on 8 December 2026 with the
20.0 build of that day and the 24.0 build of 7 December, each on its own
phone: a fresh boot, then about 3 minutes idle on the home screen with
the screen off, then `/proc/meminfo` and `dumpsys meminfo`. The phone
has 829 MB of RAM.

| | 20.0 (two boots) | 24.0 |
|---|---|---|
| MemAvailable | 448 / 423 MB | 413 MB |
| "Free RAM" (`dumpsys meminfo`) | 330 / 335 MB | 316 MB |
| Used by processes (PSS) | 403 / 398 MB | 409 MB |
| Used by the kernel | 150 / 153 MB | 157 MB |
| Swap (zram) in use | 0.2 / 0.3 MB | 6 MB |
| Memory status | normal | moderate |

The processes that differ most (PSS):

| Process | 20.0 | 24.0 |
|---|---|---|
| SystemUI | 78 MB | 97 MB |
| Settings | 8.4 MB | 14.7 MB |
| media.swcodec | 4.5 MB | 8.4 MB |
| surfaceflinger | 7.0 MB | 8.5 MB |
| system_server | 114 MB | 111 MB |
| Launcher3 | 37 MB | 34 MB |
| Phone | 19.5 MB | 17.4 MB |
| zygote | 24 MB | 14 MB |

Between two boots of the same build the figures differ by about 25 MB,
mostly with the apps that happen to be cached, so 20.0 has 10-35 MB more
available than 24.0. SystemUI is the main difference; 20.0's zygote
preloads about 10 MB more, which every app shares. Each version also
caches its own set of background processes (on 24.0 Health Connect,
Photo Picker, OnDevicePersonalization and Managed Provisioning, 5-6 MB
each); Android kills those first when memory runs short.

## Root with Magisk

The S2 has no boot image: Android's ramdisk is built into the zImage, so
Magisk can't patch it in place. Instead, the kernel's stage 1 init boots a
ramdisk from a slot on the HIDDEN partition when the slot holds a valid
copy of its own ramdisk, and a TWRP zip writes the Magisk-patched copy
there. The KERNEL partition isn't touched. This works the same as on
LOS-24.0, with the same zips.

1. Download `i9100-magisk-installer.zip` and `i9100-magisk-uninstaller.zip`
   from a LOS-24.0 release of this repository, or build them. They hold
   only the install script and work with any Magisk release:

   ```
   device/samsung/galaxys2-common/magisk/make-magisk-zips.sh <output-dir>
   ```

   Copy them to a folder on the phone together with a Magisk release APK,
   for example `/sdcard1/ROMS/Magisk/`.
2. Boot TWRP (`adb reboot recovery`) and flash the installer zip. It
   installs the newest `Magisk*.apk` in its own folder (by the APK's
   version code; a sideloaded zip searches `/sdcard1/ROMS/Magisk`,
   `/sdcard/ROMS` and `/sdcard/Download`), lets Magisk's own script patch
   the stock ramdisk that stage 1 left at `/.stock-boot.cpio`, and writes
   the result to the slot. Magisk's "Unable to find preinit dir" there is
   harmless: in Android it finds `/data/adb`.
3. Boot Android and install the Magisk APK, or use `adb install`.

Notes:

- Don't use Install or Reinstall for Magisk in the app: it would patch the
  KERNEL partition. To update Magisk, put the new APK next to the
  installer zip on the phone and flash the zip again.
- A ROM build with a different ramdisk turns the slot off by itself (it was
  made from another ramdisk) and boots without Magisk; flash the installer
  zip again. Builds with the same ramdisk keep Magisk.
- The uninstaller zip clears the slot and removes Magisk from `/data/adb`,
  including the list of apps allowed root.
- Magisk 31.1 and later don't ask for root with a popup: `su` from an app
  that isn't in the Superuser tab is refused. Add every app that needs
  root, and the ADB shell, in the Superuser tab first.

Tested with Magisk 31.1: install, `su` from the ADB shell (root in the
`magisk` context, SELinux enforcing), a reboot, the uninstaller and a
second install.

## Changelog

The changes and fixes in each build, newest first. Each build is named
after its zip, `lineage-20.0-<date>-UNOFFICIAL-i9100.zip`. Entries start
with a topic and a colon (`Updater: ...`); the release notes group them
by topic.
