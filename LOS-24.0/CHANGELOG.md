# Changelog: LineageOS 24.0 for the Galaxy S2 (i9100)

The changes and fixes in each build, newest first. Each build is named
after its zip, `lineage-24.0-<date>-UNOFFICIAL-i9100.zip`; the builds are
on the [releases page](https://github.com/rINanDO/galaxys2-patches/releases).
How the port works and how to build it is in the [README](README.md).

### 20261230 (30 December 2026)

- Boot: the phone no longer hangs in the boot animation after restoring a
  TWRP backup. A restore could leave the main folders of the internal
  storage without their security labels; the phone now repairs them at
  every start.
- Memory: the phone no longer slows down after a few days. Every software
  video decoding session, such as Facebook Reels, left about 16 MB behind
  that was only freed by a reboot; it is now freed when the video stops.
- Battery: apps in the background are frozen, so they no
  longer use the CPU until you open them again.
- Memory: apps that are closed for lack of memory right after starting in
  the background are no longer restarted again and again; they wait up to
  15 minutes. This mostly helps microG with device registration turned
  off, which was restarted more than 100 times in half an hour.
- Memory: Settings no longer starts in the background on every change of
  the mobile network status, which happened all the time on a phone with
  a SIM card that has no service.
- Kernel: release builds no longer send kernel messages to the serial
  port of the micro-USB connector; only test builds keep it for debugging
  with a JIG cable.

### 20261225 (25 December 2026)

- Video: Facebook Reels and other VP9 videos no longer show faces in blue,
  and no longer flicker while scrolling.
- Memory: VP9 videos, which the phone can only decode in software, are
  played at up to 854x480, which still fills the screen. Facebook Reels
  used two decoders of about 90 MB each at 720p, so the phone swapped
  heavily and the reels stalled; now they need about 13 MB.
- Memory: switching between apps is faster. The last app you left is now
  released after 10 seconds instead of 60, so the next app gets its
  memory, and the phone keeps more in compressed memory (zram) instead of
  reading app code back from storage again and again. Apps start faster
  when several heavy apps are opened one after another. The phone also
  reads less ahead from storage (32 KB instead of 128 KB), so less is read
  for nothing and apps start faster under memory pressure.

### 20261224 (24 December 2026)

- Memory: apps get about 160 MB more memory (1008 MB instead of 849 MB).
  The memory set aside for the video decoder and encoder, the camera,
  photo encoding and camera recording is now lent to apps while it isn't
  used, and taken back when the camera or a video starts. Opening the
  camera or starting a video can take up to half a second longer the
  first time; within 10 seconds of closing it, it's instant again.

### 20261221 (21 December 2026)

- Memory: apps that run part of themselves in a separate helper process
  (an "app zygote"), such as Netflix, no longer leave that process behind
  each time they close. The leftovers piled up until the next restart and
  made the phone slower; four of them took about 150 MB of memory.
- Memory: apps in the background are closed a little earlier, which leaves
  more memory for the app that is being opened. After opening several
  apps, the next one usually appears a few seconds sooner. Going back to
  an earlier app more often starts it again.
- Memory: Settings is no longer started in the background each time the
  battery percentage changes, only when the battery is charged.
- Lockscreen: the first swipe up after the screen turns on is missed much
  less often. Touches were ignored while the screen was still fading in,
  short and quick swipes were taken for accidental ones, and a swipe could
  get lost while the phone was still busy waking up.
- Lockscreen: "Widgets on lock screen" is off by default, because it took
  slightly diagonal swipes up. It can be turned on in Settings > Display >
  Lock screen.
- Touchscreen: the start of the first touch after the screen turns on is no
  longer lost.

### 20261218 (18 December 2026)

- Startup: after a restart, an "Apps are starting…" screen shows how many
  apps have started, which app is starting now and about how
  long it will take, based on the previous restart. When they are done it
  stays a little longer, until the phone has settled down ("Finishing up"),
  so apps aren't opened while the phone is still busy. An
  incoming call or "Continue anyway" closes it earlier. The screen turns
  on and stays on while it shows; the power button still turns it off.
  It can be turned off in Settings > System > Startup screen.
- Startup: Settings > System > Apps at startup lists the apps that start
  after a restart. Apps turned off there no longer start then, so the
  phone is ready sooner; they still start when you open them. Clock is
  not listed, so alarms always ring.

### 20261214 (14 December 2026)

- Tethering: the Wi-Fi hotspot, USB tethering and Bluetooth tethering
  share mobile data again. The hotspot turned itself off as soon as
  mobile data was on, because the program that answers DNS for connected
  devices couldn't start on this kernel.
- Buttons: Settings → System → Buttons has a backlight slider for the
  Menu and Back key lights, down to off, and the lights now go out after
  the timeout set there; before, they often stayed on much longer.
- Apps: NewPipe and Aurora Store are no longer part of the ROM, now that
  microG and MindTheGapps work. Install them yourself from their websites
  or F-Droid if you want them. On a phone that updates, a copy that has
  updated itself since it came with the ROM stays as a normal app; one
  that hasn't is removed.

### 20261213 (13 December 2026)

- Apps: NPO Start and other apps with Google's PairIP app protection
  start again instead of closing right away. The kernel ran system calls
  that a seccomp filter had blocked; the protection tests for that and
  closed the app. Android's own seccomp filters for apps and media now
  work as well.

### 20261212 (12 December 2026)

- Hotspot: other devices can see and join the Wi-Fi hotspot. The Wi-Fi
  chip stayed on its normal firmware, which can't run a hotspot, so the
  hotspot showed as on but sent nothing.
- Hotspot: Wi-Fi connects again by itself when the hotspot is turned
  off; before, it stayed off until Wi-Fi was turned off and on.
- Phone: Settings → About phone and `*#06#` show the IMEI and IMEI SV
  again.

### 20261209 (9 December 2026)

- Charging: the phone no longer shows as unplugged while it charges when
  the cable was already plugged in at boot; before, it took unplugging
  and plugging in the cable again.
- GApps: `i9100-mindthegapps-installer.zip` is new in the release. It
  installs MindTheGapps from TWRP, which MindTheGapps' own installer
  can't do on the S2, and installs Google Play services as a normal
  system app, because the S2's kernel can't load it in the form
  MindTheGapps ships it. The README's Google apps section explains how.
- Updates: a ROM update keeps Google apps and other add-ons that back
  themselves up through `addon.d`. The backup script looked for the
  LineageOS version in a folder that TWRP 3.6.1 doesn't have, and
  skipped the backup, so Google Play services lost its system rights
  and apps that need it, like YouTube, hung at start.
- Updates: "Recent changes" in Settings → System → System updates opens
  the LineageOS 24.0 changelog and "View downloads" the latest release,
  now that the releases page also lists LineageOS 20.0 builds.
- REPIT: `i9100-lanchon-repit-LOS-24.0.zip` is new in the release. It
  repartitions a phone to this ROM's layout from TWRP without erasing
  system and data, as an alternative to the PIT in Odin, and updates the
  phone's PIT too. It wipes cache and the old internal storage partition.
  The README's partition layout section explains how.

### 20261207 (7 December 2026)

- Gestures: fast swipes no longer snap back. A quick swipe up opens the
  app drawer and a quick swipe down opens the notification shade, where
  before they opened partly and fell back.
- Navigation: a new install starts with 3-button navigation instead of
  gestures, so scrolling up from near the bottom of the screen no longer
  opens the recent apps. The hardware keys work as before. Phones that
  are already set up keep their navigation mode: switch to 3-button
  navigation in Settings → System → Gestures → System navigation.

### 20261204 (4 December 2026)

- Battery: apps lose their network in the background, in Doze and in
  App Standby, as on other Android 16 phones. These restrictions did
  nothing on this kernel, so an app could keep a connection open with
  the screen off and wake the phone for every packet. Apps are told they
  are blocked, their open connections are closed at once and their DNS
  lookups fail without going out.
- Statistics: traffic is counted per app and per network again, so
  Settings shows data usage.
- Updater: a downloaded update is installed in TWRP. Before, the phone
  rebooted into TWRP without installing it. A phone on an older build
  installs this build by hand once (in TWRP, the downloaded zip is in
  `/data/lineageos_updates`); later updates install by themselves.
- Updater: "Recent changes" and "View downloads" open the GitHub
  releases page, which has the changelogs, instead of the LineageOS
  website.

### 20261203 (3 December 2026)

- USB: keyboards and mice work through an OTG adapter with a built-in
  hub. The OTG host driver never sent the split transactions a hub needs
  for low- and full-speed devices, so only USB sticks worked; it now does
  (tested with a Trust and a Dell keyboard and a Dell mouse). A hub
  plugged in empty no longer drops off after 2 s, so a device can be
  plugged into it later.
- USB: Ctrl-Alt-Del on a USB keyboard no longer restarts the phone at
  once.
- Wi-Fi: after a short loss of the router, Wi-Fi could stay connected
  without internet until it was turned off and on. It reconnects in
  place and the new connection lost its routes in a race with clearing
  the old address (about 1 in 7 forced router losses before, 0 in 8 with
  the fix).
- Graphics: fixed a crash in the Mali driver's uniform lookup that could
  restart SurfaceFlinger (the screen) during boot or crash an app's
  rendering. It read past the end of a shader variable name.

### 20261202 (2 December 2026)

- Display: auto-brightness is about twice as bright indoors. Its nits
  table described a different panel; it now uses the ld9040's real
  candela steps (30-300 cd/m2), so in a normal room the screen gets
  about 70-100 cd/m2 instead of 40.
- Display: LiveDisplay's adaptive backlight (the panel's ACL, which
  dims bright and white screens from 70 cd/m2 up) is off by default.
- FM radio: the LineageOS FM Radio app works with the Si4709 tuner,
  through wired headphones as the antenna, with RDS station name and
  radio text. Its sound plays like media, so the volume keys and the
  speaker work.
- Apps: NewPipe 0.29.3 and Aurora Store 4.8.5 are included, as the
  official signed releases, so a copy installed from the same source
  counts as an update and both keep updating themselves.

### 20261201 (1 December 2026)

- Sensors: the accelerometer runs at the rate the apps ask for instead
  of always about 94 Hz. With the screen on, auto-rotate alone now gets
  about 14 readings a second; in a game whose ad libraries watch the
  sensors, system_server's real-time sensor thread uses about 4.5x less
  CPU (1390 -> 310 ms per 30 s).

### 20261130 (30 November 2026)

- Notification shade: opening it is smoother. The median frame went
  from about 55 to 36 ms and janky frames from about 55% to 40%; it
  still doesn't reach 60 fps.
  - SystemUI no longer drops the shade's graphics memory right after
    every close, only when it stays closed for 10 s.
  - The GPU clock now goes from 100 straight to 267 MHz when the GPU
    gets busy and steps down later; before, a short animation never got
    past 160 MHz.
  - With seconds shown, the status bar clock no longer re-measures the
    whole shade every second; a new time of the same width only redraws.
  - The shade goes on its own display window instead of being copied
    into the framebuffer by SurfaceFlinger with the GPU on every frame
    (libhwc); SurfaceFlinger uses about 20% less CPU while it moves.
  - The wallpaper no longer zooms while the shade opens or an app
    launches, so it can stay on a display window too.
- SystemUI no longer runs a full garbage collection after every shade
  close (about 0.7 s of CPU each time, right as you return to the app).
  Persistent processes count as foreground for the garbage collector
  again.
- Kernel: the GPU clock and voltage controls
  (`/sys/class/misc/gpu_{clock,voltage}_control`) wrote past the 4210's
  3-step DVFS table and were world-writable; they now use the real
  table size and are root-only.

- GPS: assisted GPS works. The GNSS HAL may resolve host names, and it
  gets the registered cell as reference location, so the SiRF library
  asks `supl.google.com` for assistance data. A cold start gets a fix in
  about 20 s instead of about 150 s.
- USB host: the modem's internal USB bus is hidden from apps again. The
  overlay still used the pre-Android 11 name `config_usbHostBlacklist`.
- Camera: zoom works again after a 1080p recording. The M5MO ignores zoom
  while it outputs 1080p, and Open Camera doesn't restart the preview after
  recording, so the camera HAL now restarts it at 720p itself.
- Camera: zoom works during 1080p recording, up to 2.13×. The M5MO
  ignores its own zoom at 1080p, so the FIMC scaler now crops the middle
  of the frame and scales it back up (kernel and camera HAL). 2.13× keeps
  30 fps without dropped frames; above about 2.5× FIMC can't keep up, so
  the kernel refuses more than 2.4×. Above 1.5× a 720p recording, zoomed
  by the camera itself, keeps more detail.
- Wi-Fi: verbose logging is no longer forced on in these userdebug
  builds; it follows the developer option again. It logged several lines
  a second.

### 20261129 (29 November 2026)

- Updater: new builds show up in Settings → System → System updates,
  from the GitHub releases of this repository. Install this build by
  hand; later builds can come through the Updater.
- Updater: the System updates page no longer takes seconds per frame.

### 20261128 (28 November 2026)

- Kernel: no more complete freezes from an ashmem deadlock, seen while
  starting playback in DS audio under memory pressure.
- Kernel (second build of 28 November, same zip name): apps no longer
  crash at random while their code is JIT-compiled, seen in Netflix
  right after it was installed.

### 20261127 (27 November 2026)

- Kernel: SD cards mount again. The FAT driver now accepts vold's
  `time_offset=` option, and file times use the device's time zone.

### 20261126 (26 November 2026)

- Kernel: the lowmemorykiller kills cached apps instead of letting them
  thrash in zram, which caused multi-second freezes and input ANRs.
- Kernel: no more freezes and swapping during video playback when the
  contiguous ION heap is full (gralloc's fallback no longer wakes kswapd
  for 1 MB and 64 KB chunks).
- `frameworks_av` 0022: Widevine content plays in ExoPlayer apps; NPO
  Start no longer stops after the ad with error 35000.
