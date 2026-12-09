#!/usr/bin/env python3
#
# Publishes an i9100 build as an OTA update for the LineageOS Updater app.
#
# Usage: ./publish-ota.py [--dry-run] <lineage-24.0-YYYYMMDD-UNOFFICIAL-i9100.zip>
#
# 1. Creates the GitHub release lineage-24.0-YYYYMMDD in galaxys2-patches,
#    Its notes are the entries in ../CHANGELOG.md of all builds since
#    the previous release (the newest older build in i9100.json), grouped
#    by topic, followed by an install note and the zip's sha256. A file
#    notes/YYYYMMDD.md next to this script replaces the generated changes,
#    as for the first release, which summarizes the whole port.
# 2. Uploads the zip to it, with the Magisk installer and uninstaller zips
#    made by make-magisk-zips.sh of the device tree, the MindTheGapps
#    installer zip made by make-mindthegapps-zip.sh, the REPIT zip made by
#    make-repit-zip.sh and the TWRP recovery tar
#    for Odin and the partition table (PIT) from recoveries/ of the source
#    tree. When the release already
#    has a file with the same name but other contents (a second build of the
#    same day, a changed installer), the old file is replaced.
# 3. Adds the build to i9100.json next to this script, commits that file and
#    pushes it. The Updater on the phone reads it from GitHub through the
#    lineage.updater.uri property of the device tree.
#
# The GitHub token comes from git's credential store (the one `git push`
# uses); it needs write access to the repository's contents.
#
# --dry-run prints what would happen and changes nothing.

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

REPO = "rINanDO/galaxys2-patches"
DEVICE = "i9100"
HERE = os.path.dirname(os.path.abspath(__file__))
CHANGELOG = os.path.join(HERE, "..", "CHANGELOG.md")
JSON_FILE = os.path.join(HERE, f"{DEVICE}.json")
API = f"https://api.github.com/repos/{REPO}"
UPLOADS = f"https://uploads.github.com/repos/{REPO}"
# galaxys2-patches sits in patches/ of the source tree
MAGISK_ZIPS = os.environ.get("MAGISK_ZIPS_SCRIPT", os.path.join(
    HERE, "..", "..", "..", "..",
    "device", "samsung", "galaxys2-common", "magisk", "make-magisk-zips.sh"))
MINDTHEGAPPS_ZIP = os.environ.get("MINDTHEGAPPS_ZIP_SCRIPT", os.path.join(
    HERE, "..", "..", "..", "..",
    "device", "samsung", "galaxys2-common", "mindthegapps",
    "make-mindthegapps-zip.sh"))
REPIT_ZIP = os.environ.get("REPIT_ZIP_SCRIPT", os.path.join(
    HERE, "..", "..", "..", "..",
    "device", "samsung", "galaxys2-common", "repit", "make-repit-zip.sh"))
TWRP_TAR = os.environ.get("TWRP_TAR", os.path.join(
    HERE, "..", "..", "..", "..", "recoveries", "twrp-3.6.1_9.0-i9100.tar"))
PIT = os.environ.get("PIT_FILE", os.path.join(
    HERE, "..", "..", "..", "..", "recoveries", "i9100-LOS-24.0.pit"))


def die(msg):
    sys.exit(f"publish-ota: {msg}")


def github_token():
    query = "protocol=https\nhost=github.com\n\n"
    out = subprocess.run(["git", "credential", "fill"], input=query,
                         capture_output=True, text=True,
                         env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    for line in out.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    die("no GitHub token in git's credential store")


def api(token, method, url, body=None, data=None, headers=None):
    hdrs = {"Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"}
    if body is not None:
        data = json.dumps(body).encode()
        hdrs["Content-Type"] = "application/json"
    hdrs.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return 404, None
        die(f"{method} {url}: HTTP {e.code}: {e.read().decode(errors='replace')}")


def zip_metadata(path):
    with zipfile.ZipFile(path) as z:
        text = z.read("META-INF/com/android/metadata").decode()
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


def sha256sum(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def magisk_zips(outdir):
    """Builds the Magisk installer and uninstaller zips; returns their paths."""
    if not os.path.exists(MAGISK_ZIPS):
        die(f"{MAGISK_ZIPS} not found; set MAGISK_ZIPS_SCRIPT")
    out = subprocess.run([MAGISK_ZIPS, outdir], check=True,
                         capture_output=True, text=True).stdout
    return out.split()


def installer_zips(outdir):
    """Builds the Magisk, MindTheGapps and REPIT zips; returns their paths."""
    zips = magisk_zips(outdir)
    for script, var in ((MINDTHEGAPPS_ZIP, "MINDTHEGAPPS_ZIP_SCRIPT"),
                        (REPIT_ZIP, "REPIT_ZIP_SCRIPT")):
        if not os.path.exists(script):
            die(f"{script} not found; set {var}")
        zips += subprocess.run([script, outdir], check=True,
                               capture_output=True, text=True).stdout.split()
    return zips


def upload_asset(token, rel, path, ctype="application/zip"):
    """Attaches `path` to the release unless it already has the same file."""
    name = os.path.basename(path)
    sha = sha256sum(path)
    for asset in rel.get("assets", []):
        if asset["name"] != name:
            continue
        if asset.get("digest") == f"sha256:{sha}":
            print(f"The release already has {name}")
            return
        print(f"Replacing the release's older {name}")
        api(token, "DELETE", f"{API}/releases/assets/{asset['id']}")
    size = os.path.getsize(path)
    print(f"Uploading {name} ({size / 1e6:.1f} MB)...")
    with open(path, "rb") as f:
        api(token, "POST",
            f"{UPLOADS}/releases/{rel['id']}/assets?name={urllib.parse.quote(name)}",
            data=f, headers={"Content-Type": ctype,
                             "Content-Length": str(size)})
    print(f"Uploaded {name}")


def changelog_builds():
    """{date: [bullet, ...]} from CHANGELOG.md, one line per bullet plus one
    per nested bullet."""
    with open(CHANGELOG) as f:
        text = f.read()
    builds = {}
    for sec in re.finditer(r"^### (\d{8})\b.*?\n(.*?)(?=^##+ |\Z)",
                           text, re.M | re.S):
        bullets = re.split(r"^- ", sec.group(2).strip(), flags=re.M)
        builds[sec.group(1)] = [flatten(b) for b in bullets if b.strip()]
    if not builds:
        die("no '### <date>' entries in CHANGELOG.md")
    return builds


def flatten(bullet):
    """One bullet's text on one line; its nested "  - " bullets stay
    separate lines, each joined to one line, as "  - text"."""
    parts = re.split(r"^\s+- ", bullet, flags=re.M)
    return "\n".join([" ".join(parts[0].split())] +
                     [f"  - {' '.join(p.split())}" for p in parts[1:]])


def previous_release(date):
    """Date of the newest build in the OTA list that is older than `date`."""
    with open(JSON_FILE) as f:
        dates = [re.search(r"-(\d{8})-", b["files"][0]["filename"]).group(1)
                 for b in json.load(f)]
    older = [d for d in dates if d < date]
    return max(older) if older else None


def changes_since(prev, date):
    """The changelog bullets of the builds after release `prev` up to `date`,
    grouped by their topic (the text before the first colon)."""
    builds = changelog_builds()
    if date not in builds:
        die(f"no '### {date}' entry in CHANGELOG.md; add it first")
    topics = {}
    for d in sorted(builds):
        if (prev is None or d > prev) and d <= date:
            for bullet in builds[d]:
                topic, sep, text = bullet.partition(": ")
                if not sep:
                    topic, text = "Other", bullet
                # "Kernel (second build ...)" and "`frameworks_av` 0022" ->
                # topic "Kernel" / "`frameworks_av`", details stay in the text
                topic = re.sub(r"\s*\(.*?\)", "", topic)
                head, _, rest = topic.partition(" ")
                if rest:
                    text = f"{rest}: {text}"
                text = text[:1].upper() + text[1:]
                topics.setdefault(head, []).append(text)
    lines = []
    for topic, texts in topics.items():
        lines.append(f"### {topic}\n")
        lines += [f"- {t}" for t in texts]
        lines.append("")
    return "\n".join(lines).strip()


def release_notes(prev, changes, name, sha):
    if prev:
        changes = f"Changes since the {prev} release:\n\n{changes}"
    return f"""{changes}

---

**Install:** flash `{name}` in TWRP, or update in Settings → System → \
System updates on a build that already gets OTA updates.

**TWRP:** `{os.path.basename(TWRP_TAR)}` is TWRP 3.6.1 for the i9100; flash \
it with Odin (PDA/AP slot). It holds only `recovery.img`.

**Partition table:** `{os.path.basename(PIT)}` is the layout these builds use on \
a 16 GB S2: system (FACTORYFS) 2 GiB, recovery 32 MiB, cache 76 MiB, data \
12.5 GiB, which also holds internal storage (UMS shrinks to 8 MiB); EFS, \
modem and the bootloader partitions keep their stock size. Repartitioning \
with it in Odin (Re-Partition + PIT) erases system, data, cache and internal \
storage, so back up first; flash TWRP in the same Odin run and format \
system, data and cache in TWRP afterwards.

**Repartition without erasing:** `i9100-lanchon-repit-LOS-24.0.zip` is Lanchon's REPIT set up for this layout. Copy it to the phone, copy it to `/tmp` in TWRP's file manager and flash it from there: it resizes the partitions in place, keeps system, data and recovery, and writes the new layout to the phone's PIT too, so Odin flashes keep working. It wipes cache and the old internal storage partition (UMS), so copy files from internal storage to a PC or SD card first; data must be ext4, not f2fs. On a phone with the stock layout it moves a lot of data and takes a long time; keep it on the charger.

**Magisk:** copy `i9100-magisk-installer.zip` from this release to the phone \
next to a Magisk release APK (for example in `/sdcard/ROMS`) and flash it in \
TWRP; `i9100-magisk-uninstaller.zip` removes Magisk again. Don't install \
Magisk from the app. A ROM update turns Magisk off when the ramdisk changed; \
flash the installer zip again.

**Google apps:** these builds come without them, and on the S2's 1 GB of RAM \
they cost about 100 MB more memory in use. To try them anyway, copy \
`i9100-mindthegapps-installer.zip` from this release next to \
`MindTheGapps-17.0.0-arm-*.zip` (the 32-bit arm package) and flash the \
installer in TWRP, not the MindTheGapps zip itself. See the README for why.

After installing Google apps, leave the phone on the charger and on Wi-Fi \
for about half an hour. In that time the Play Store updates itself and Play \
services sets itself up, which keeps the phone so busy that it reacts slowly \
and can show "isn't responding" messages, also for System UI: choose \
**Wait**. This happens once; afterwards the phone runs normally. A ROM update \
keeps the Google apps from build 20261209 on; if they are gone after an \
update anyway (Play services stops, apps like YouTube don't start), flash \
the installer zip again.

**sha256:** `{sha}`"""


def main():
    args = sys.argv[1:]
    dry = "--dry-run" in args
    args = [a for a in args if a != "--dry-run"]
    if len(args) != 1:
        die("usage: publish-ota.py [--dry-run] <zip>")
    zpath = os.path.abspath(args[0])
    for path, var in ((TWRP_TAR, "TWRP_TAR"), (PIT, "PIT_FILE")):
        if not os.path.exists(path):
            die(f"{path} not found; set {var}")
    name = os.path.basename(zpath)
    m = re.fullmatch(rf"lineage-(\d+\.\d+)-(\d{{8}})-([A-Z]+)-{DEVICE}\.zip", name)
    if not m:
        die(f"{name}: expected lineage-<version>-<date>-<type>-{DEVICE}.zip")
    version, date, rtype = m.groups()
    tag = f"lineage-{version}-{date}"

    meta = zip_metadata(zpath)
    if DEVICE not in meta.get("pre-device", "").split(","):
        die(f"{name} is not a {DEVICE} build")
    # The build keeps older zip names in out/ as hard links to the newest
    # zip, so the name alone doesn't prove which build a file holds.
    built = datetime.datetime.fromtimestamp(int(meta["post-timestamp"]),
                                            datetime.timezone.utc)
    if built.strftime("%Y%m%d") != date:
        die(f"{name} holds the build of {built:%Y%m%d}, not {date} "
            "(an old zip name linked to a newer build?)")
    size = os.path.getsize(zpath)
    print(f"Hashing {name} ({size / 1e6:.0f} MB)...")
    sha = sha256sum(zpath)
    prev = previous_release(date)
    custom = os.path.join(HERE, "notes", f"{date}.md")
    if os.path.exists(custom):
        with open(custom) as f:
            notes = release_notes(None, f.read().strip(), name, sha)
    else:
        notes = release_notes(prev, changes_since(prev, date), name, sha)
    url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"

    entry = {
        "datetime": int(meta["post-timestamp"]),
        "type": rtype,
        "version": version,
        "files": [{
            "filename": name,
            "os_patch_level": meta.get("post-security-patch-level"),
            "os_sdk_level": int(meta["post-sdk-level"]) if "post-sdk-level" in meta else None,
            "ota_property_files": meta.get("ota-property-files", "").strip() or None,
            "sha256": sha,
            "size": size,
            "url": url,
        }],
    }
    entry["files"][0] = {k: v for k, v in entry["files"][0].items() if v is not None}

    print(f"Release:  {tag}")
    print(f"Zip URL:  {url}")
    print(f"sha256:   {sha}")
    print(f"Built:    {meta['post-timestamp']} (post-timestamp)")
    print(f"Notes:\n{notes}\n")
    if dry:
        with tempfile.TemporaryDirectory() as tmp:
            zips = [os.path.basename(z) for z in installer_zips(tmp)]
        zips += [os.path.basename(TWRP_TAR), os.path.basename(PIT)]
        print(f"Dry run: would also upload {', '.join(zips)}")
        print("Dry run: would create/update the release, upload the zip and push "
              f"this entry to {os.path.relpath(JSON_FILE)}:")
        print(json.dumps(entry, indent=2))
        return

    token = github_token()

    status, rel = api(token, "GET", f"{API}/releases/tags/{tag}")
    if status == 404:
        _, rel = api(token, "POST", f"{API}/releases", body={
            "tag_name": tag, "target_commitish": "main",
            "name": f"LineageOS {version} for {DEVICE} - {date}", "body": notes})
        print(f"Created release {rel['html_url']}")
    else:
        api(token, "PATCH", f"{API}/releases/{rel['id']}", body={"body": notes})
        print(f"Release {tag} exists; updated its notes")

    upload_asset(token, rel, zpath)
    upload_asset(token, rel, TWRP_TAR, "application/x-tar")
    upload_asset(token, rel, PIT, "application/octet-stream")
    with tempfile.TemporaryDirectory() as tmp:
        for path in installer_zips(tmp):
            upload_asset(token, rel, path)

    with open(JSON_FILE) as f:
        builds = json.load(f)
    builds = [b for b in builds if b["files"][0]["filename"] != name]
    builds.append(entry)
    builds.sort(key=lambda b: b["datetime"], reverse=True)
    with open(JSON_FILE, "w") as f:
        json.dump(builds, f, indent=2)
        f.write("\n")

    git = ["git", "-C", HERE]
    subprocess.run(git + ["add", JSON_FILE], check=True)
    if subprocess.run(git + ["diff", "--cached", "--quiet"]).returncode == 0:
        print(f"{os.path.basename(JSON_FILE)} already lists this build")
        return
    msg = f"LOS-24.0: ota: Add {name}"
    if os.environ.get("OTA_COMMIT_TRAILERS"):  # extra lines for the commit
        msg += "\n\n" + os.environ["OTA_COMMIT_TRAILERS"]
    subprocess.run(git + ["commit", "-q", "-m", msg], check=True)
    subprocess.run(git + ["push", "-q", "origin", "HEAD:main"], check=True)
    print(f"Pushed {os.path.basename(JSON_FILE)}; the Updater now offers {name}")


if __name__ == "__main__":
    main()
