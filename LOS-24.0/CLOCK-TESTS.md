# Clock speed tests: LineageOS 24.0 on the Galaxy S2 (i9100)

Can a faster CPU or GPU make the Galaxy S2 feel quicker? These tests,
run on 30 December 2026 on a test phone, compared the stock clock speeds
with the higher speeds the kernel can run.

## Result

Keep the stock speeds: CPU 1200 MHz, GPU 267 MHz.

- **CPU at 1400 MHz:** about 14 % more raw processor speed, but apps
  don't start faster, and the notification shade gets only a little
  smoother. App starts on this phone wait on storage and memory, not on
  the processor.
- **GPU at 400 MHz:** not stable. The GPU hung within seconds and Android
  restarted three times.
- **GPU at 350 MHz:** stable, but almost no difference.

## What the kernel offers

### CPU (Exynos 4210, two Cortex-A9 cores)

The kernel's frequency table goes up to 1400 MHz, with 1300 and
1400 MHz at 1325 and 1350 mV. At boot the kernel limits the CPU to the
stock 1200 MHz (`policy->max = 1200000` in
`arch/arm/mach-exynos/cpufreq.c`). With root you can raise the limit
until the next reboot:

```
echo 1400000 > /sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq
```

There is no setting for it in the ROM. The kernel removes the 1300 and
1400 MHz steps itself on chips that are not rated for them.

1500 or 1600 MHz is not in the kernel. Those speeds exist only for the
newer Exynos 4212/4412 chips; on the 4210 they would need new clock
entries and voltages above 1.35 V.

### GPU (Mali-400 MP4)

The GPU has three speed steps: 100, 160 and 267 MHz. It moves up when it
is busy (100 to 160 MHz at 50 % load, 160 to 267 MHz at 60 %). With root,
the old overclocking controls of custom S2 kernels can set other speeds
and voltages, up to 800 MHz and 1.3 V:

```
/sys/class/misc/gpu_clock_control/gpu_control      e.g. "100 160 350"
/sys/class/misc/gpu_voltage_control/gpu_control    e.g. "950000 950000 1075000"
```

The kernel does not check whether the chip can handle what you set.

## How it was tested

Each configuration ran the same script, with a minute of cool-down
between runs:

- **CPU speed:** SHA-256 over 40 MB from memory, 3 times.
- **App starts:** cold starts (`am start -W -S`) of Settings, Total
  Commander, NOS and DevCheck, 3 rounds.
- **Smoothness:** frame times from `dumpsys gfxinfo` while scrolling the
  Settings list 12 times and opening and closing the notification shade
  12 times. A frame is janky when it misses the 16.7 ms deadline of the
  60 Hz screen.
- **Temperature:** the chip sensor (`s5p-tmu`) before and after.

The first run after a reboot is always slower, because the apps are
still being read from storage. So the fair comparison is between runs
where the apps had already been loaded once.

## Results

### CPU: 1200 vs 1400 MHz

Both runs after the apps had already been loaded; app starts are the
average of 3.

| | 1400 MHz | 1200 MHz (stock) |
|---|---|---|
| SHA-256 over 40 MB | **833 ms** | 940 ms |
| Settings start | 2.09 s | 1.87 s |
| Total Commander start | 1.35 s | 1.34 s |
| NOS start | 3.02 s | 2.84 s |
| DevCheck start | 4.12 s | 4.17 s |
| Settings scrolling, janky frames | 3.2 % | 5.7 % |
| Notification shade, janky frames | **31 %** | 35 % |
| Chip temperature after the run | 60 °C | 60 °C |

Over all runs, the notification shade had 31–32 % janky frames at
1400 MHz and 35–37 % at 1200 MHz; the median frame time went down by a
few milliseconds. The app starts differ by less than the spread between
runs. The CPU spent about 2 minutes per run at 1400 MHz without errors.

The first comparison looked like 30–40 % faster app starts at 1400 MHz,
but there the stock run came right after a reboot. Repeating it in the
order stock, 1400 MHz, stock showed that the difference came from the
apps already being loaded, not from the clock speed.

### GPU: 267 vs 350 vs 400 MHz

CPU at 1200 MHz in all three.

| | 267 MHz (stock) | 350 MHz @ 1075 mV | 400 MHz @ 1125 mV |
|---|---|---|---|
| Settings scrolling, janky frames | 3.4–5.7 % | 2.3 % | GPU hung |
| Notification shade, janky frames | 35–37 % | 35 % | GPU hung |
| Notification shade, median frame | 36–40 ms | 36 ms | GPU hung |

At 400 MHz the GPU failed within seconds:

```
Mali: ERR: .../mali/common/mali_l2_cache.c
           mali_l2_cache_invalidate_all_pages() 408
           Failed to invalidate page cache
Mali: Mali PP: Job 53430 timed out on core Mali_PP3
```

The screen froze, apps stopped responding, and Android's watchdog
restarted the system three times until the phone was rebooted. Custom
kernels used to run the S2 GPU at 400 MHz or more; whether that works
differs from chip to chip, and on this one it does not.

The notification shade is the slowest animation on the phone, with about
a third of its frames late. A faster CPU helped it more than a faster
GPU, so it is limited mainly by the processor and memory.

## Conclusion

The S2 feels slow mainly when apps have to be read back from storage
after memory runs out; see [MEMORY-TESTS.md](MEMORY-TESTS.md). Clock
speed doesn't change that. 1400 MHz is safe on the tested phone but
gains too little to make it the default, and it costs battery under
load. Overclocking the GPU is not recommended.
