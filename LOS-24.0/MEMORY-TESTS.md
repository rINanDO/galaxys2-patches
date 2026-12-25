# Memory tests: LineageOS 24.0 on the Galaxy S2 (i9100)

The Galaxy S2 has 1 GB of RAM. Of that, about 1008 MB is usable, and
512 MB of compressed swap (zram) sits on top. Modern apps don't all fit.
When several heavy apps are opened one after another, Android has to
choose between two options:

- compress app memory into zram, which costs processor time;
- drop cached app code and read it back from the eMMC later, which costs
  waiting on storage.

On this phone, reading from the eMMC was the main cause of lag after
opening a lot of apps.

These tests, run on 24 and 25 December 2026, looked for settings that
read less from storage and start apps faster. The winning settings are
in the build after 20261224 (see [CHANGELOG.md](CHANGELOG.md)).

## Result

| | Old settings | Current settings | Change |
|---|---|---|---|
| Average app launch | 20.7 s | 14.8 s | 28 % faster |
| Read from the eMMC per test | 10.1 GB | 4.8 GB | 52 % less |
| Time spent waiting for storage | 24 % | 8 % | |

The current settings are:

| Setting | Old | Current | Where |
|---|---|---|---|
| Swappiness | 100 | 150 | `galaxys2-common` `configs/tweaks.rc` |
| Previous app kept protected | 60 s | 10 s on low-RAM devices | `frameworks_base` patch 0044 |
| eMMC read-ahead | 128 KB | 32 KB | `galaxys2-common` `configs/tweaks.rc` |

The kernel limited swappiness to 100 before. A kernel change (`mm: Allow
swappiness up to 200`) raised that limit.

- **Swappiness 150:** the kernel moves more app memory into zram, so it
  has to throw away less cached app code.
- **10 seconds:** Android protects the app you just left for 10 seconds
  instead of 60. After that its memory can go to the next app.
- **Read-ahead:** each time the kernel reads from the eMMC, it also reads
  this much extra in case it's needed next. Under memory pressure most
  reads are small pieces of app code, so with 128 KB most of the extra was
  thrown away again unused.

## How the test works

1. A test phone reboots and is left alone for 2 minutes.
2. It opens YouTube, Netflix, NPO Start, Maps, Facebook Lite, TikTok
   Lite, Play Store, Jelly and OpenCamera, one after another. For each
   app it waits for the app to show (`am start -W`), swipes twice, and
   moves on after about 18 seconds.
3. It then opens the first six apps again (round 2).
4. A sampler records memory, swap, page faults, eMMC reads and storage
   wait every two seconds.

Each run takes about 10 minutes and has 15 launches. "Launch" is the time
from the start request until the app is shown.

**Noise:** runs with the same settings differ by about ±3 s on average.
Single first starts of TikTok, Play Store and Jelly vary the most (8 to
59 s). Settings were therefore always compared on the same build, with
at least two runs each, in alternating order.

## Results on the new builds

Average per setting. All runs on 25 December, on builds with the same
code apart from the setting tested.

| Setting | Runs | Avg launch | eMMC read | Storage wait | Result |
|---|---|---|---|---|---|
| Old: swappiness 100, 60 s | 2 | 20.7 s | 10.1 GB | 24 % | old default |
| Swappiness 150, 10 s (read-ahead 128 KB) | 3 | 17.4 s | 8.1 GB | 18 % | kept |
| + read-ahead 64 KB | 2 | 16.8 s | 6.0 GB | 12 % | |
| **+ read-ahead 32 KB** | 5 | **14.8 s** | **4.8 GB** | **8 %** | **kept, current** |
| + read-ahead 16 KB | 2 | 14.1 s | 4.6 GB | 9 % | no gain, see below |
| 32 KB + swappiness 200 | 1 | 26.6 s | 3.5 GB | 2.5 % | much slower |
| 32 KB + vfs_cache_pressure 50 | 2 | 15.3 s | 5.3 GB | 9 % | slower, more reads |
| Earlier kills of cached apps (200/240 MB) | 3 | 19.4 s | 8.7 GB | 17 % | slower |

### Per app

Average launch time in seconds.

| App | Round | Old settings | Swappiness 150, 10 s | + read-ahead 32 KB |
|---|---|---|---|---|
| YouTube | 1 | 12.3 | 12.6 | 12.1 |
| Netflix | 1 | 19.3 | 16.4 | 14.1 |
| NPO Start | 1 | 9.1 | 8.3 | 7.9 |
| Maps | 1 | 42.0 | 19.3 | 15.6 |
| Facebook Lite | 1 | 12.3 | 12.7 | 14.7 |
| TikTok Lite | 1 | 38.7 | 43.5 | 38.9 |
| Play Store | 1 | 25.7 | 32.7 | 23.4 |
| Jelly | 1 | 29.3 | 23.3 | 13.0 |
| OpenCamera | 1 | 4.6 | 4.6 | 3.1 |
| YouTube | 2 | 15.9 | 10.5 | 9.8 |
| Netflix | 2 | 17.0 | 17.1 | 14.0 |
| NPO Start | 2 | 18.7 | 7.4 | 6.8 |
| Maps | 2 | 24.0 | 21.6 | 11.5 |
| Facebook Lite | 2 | 12.7 | 10.0 | 10.2 |
| TikTok Lite | 2 | 27.8 | 21.4 | 27.0 |

The biggest gains are for apps that are opened again (round 2) and for
Maps and Jelly. TikTok Lite gains little, because its own video decoder
keeps the processor busy whatever the memory settings.

## What didn't help

- **Read-ahead 16 KB:** tested in the same series as two 32 KB runs.
  16 KB got 14.4 and 13.8 s, against 13.8 and 13.0 s for 32 KB, with
  about the same reads. Its average in the table looks a little better
  only because the 32 KB average includes three earlier, slower runs.
- **Swappiness 200:** read the least of all runs, but apps took almost
  twice as long to start. The processor was busy compressing and
  decompressing zram instead of starting apps. Fewer eMMC reads only help
  if they don't cost more processor time.
- **vfs_cache_pressure 50:** the kernel keeps file and folder information
  longer, but that memory then isn't available for cached app code. It
  was slower and read more.
- **Killing cached apps earlier (200/240 MB instead of 150/180 MB):**
  looked like a win on the older system, against a single, unusually slow
  baseline run. On the new builds it was slower in all three runs, both
  set through the framework overlay and through `tweaks.rc`.
- **Larger read-ahead (256 and 512 KB):** tested on the older system.
  512 KB read more and was slower.
- **zram 768 MB with swappiness 180:** fewer eMMC reads, but the kernel
  had to free memory itself 3 to 4 times more often (allocstall), and
  launches weren't reliably faster.
- **zcache (compressed page cache, `CONFIG_CLEANCACHE`):** two versions
  tested; both were worse than without.

## What's left

Most of what is still read during the test is app code that doesn't fit
in 1 GB together with the other apps. Further gains would need apps that
use less memory, such as lite versions, or fewer apps open at once,
rather than other kernel settings.
