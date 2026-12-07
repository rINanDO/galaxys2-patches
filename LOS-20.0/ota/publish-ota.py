#!/usr/bin/env python3
#
# Publishes an i9100 build as an OTA update for the LineageOS Updater app.
#
# Usage: ./publish-ota.py [--dry-run] <lineage-20.0-YYYYMMDD-UNOFFICIAL-i9100.zip>
#
# 1. Creates the GitHub release lineage-20.0-YYYYMMDD in galaxys2-patches.
#    The release is never marked "Latest": that stays the newest LOS-24.0
#    release, whose Updater links to releases/latest. Its notes are the changelog entries in ../README.md of all builds since
#    the previous release (the newest older build in i9100.json), grouped
#    by topic, followed by an install note and the zip's sha256. A file
#    notes/YYYYMMDD.md next to this script replaces the generated changes.
# 2. Uploads the zip to it. When the release already has a zip with the
#    same name but other contents (a second build of the same day), the old
#    zip is replaced.
# 3. Adds the build to i9100.json next to this script, commits that file and
#    pushes it. The Updater on the phone reads it from GitHub through the
#    lineage.updater.uri property of the device tree. The LineageOS 20.0
#    Updater reads the old format, {"response": [...]}, not the list of the
#    LOS-24.0 one.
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
import urllib.error
import urllib.parse
import urllib.request
import zipfile

REPO = "rINanDO/galaxys2-patches"
DEVICE = "i9100"
HERE = os.path.dirname(os.path.abspath(__file__))
README = os.path.join(HERE, "..", "README.md")
JSON_FILE = os.path.join(HERE, f"{DEVICE}.json")
API = f"https://api.github.com/repos/{REPO}"
UPLOADS = f"https://uploads.github.com/repos/{REPO}"
VERSION = "20.0"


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
    """{date: [bullet, ...]} from the README's changelog, one line per bullet
    plus one per nested bullet."""
    with open(README) as f:
        text = f.read()
    m = re.search(r"^## Changelog\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        die("no '## Changelog' section in the README")
    builds = {}
    for sec in re.finditer(r"^### (\d{8})\b.*?\n(.*?)(?=^### |\Z)",
                           m.group(1), re.M | re.S):
        bullets = re.split(r"^- ", sec.group(2).strip(), flags=re.M)
        builds[sec.group(1)] = [flatten(b) for b in bullets if b.strip()]
    return builds


def flatten(bullet):
    """One bullet's text on one line; its nested "  - " bullets stay
    separate lines, each joined to one line, as "  - text"."""
    parts = re.split(r"^\s+- ", bullet, flags=re.M)
    return "\n".join([" ".join(parts[0].split())] +
                     [f"  - {' '.join(p.split())}" for p in parts[1:]])


def read_builds():
    with open(JSON_FILE) as f:
        return json.load(f)["response"]


def previous_release(date):
    """Date of the newest build in the OTA list that is older than `date`."""
    dates = [re.search(r"-(\d{8})-", b["filename"]).group(1)
             for b in read_builds()]
    older = [d for d in dates if d < date]
    return max(older) if older else None


def changes_since(prev, date):
    """The changelog bullets of the builds after release `prev` up to `date`,
    grouped by their topic (the text before the first colon)."""
    builds = changelog_builds()
    if date not in builds:
        die(f"no '### {date}' entry in the README's changelog; add it first")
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
System updates on a build that already gets OTA updates. This is \
LineageOS 20.0 (Android 13); the LineageOS 24.0 builds are separate \
releases, and neither one's Updater offers the other's builds.

**sha256:** `{sha}`"""


def main():
    args = sys.argv[1:]
    dry = "--dry-run" in args
    args = [a for a in args if a != "--dry-run"]
    if len(args) != 1:
        die("usage: publish-ota.py [--dry-run] <zip>")
    zpath = os.path.abspath(args[0])
    name = os.path.basename(zpath)
    m = re.fullmatch(rf"lineage-(\d+\.\d+)-(\d{{8}})-([A-Z]+)-{DEVICE}\.zip", name)
    if not m:
        die(f"{name}: expected lineage-<version>-<date>-<type>-{DEVICE}.zip")
    version, date, rtype = m.groups()
    if version != VERSION:
        die(f"{name} is not a LineageOS {VERSION} build; publish it with "
            f"LOS-{version}/ota/publish-ota.py")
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

    # The fields the LineageOS 20.0 Updater reads (Utils.parseJsonUpdate)
    entry = {
        "datetime": int(meta["post-timestamp"]),
        "filename": name,
        "id": sha,
        "romtype": rtype,
        "size": size,
        "url": url,
        "version": version,
    }

    print(f"Release:  {tag}")
    print(f"Zip URL:  {url}")
    print(f"sha256:   {sha}")
    print(f"Built:    {meta['post-timestamp']} (post-timestamp)")
    print(f"Notes:\n{notes}\n")
    if dry:
        print("Dry run: would create/update the release, upload the zip and push "
              f"this entry to {os.path.relpath(JSON_FILE)}:")
        print(json.dumps(entry, indent=2))
        return

    token = github_token()

    status, rel = api(token, "GET", f"{API}/releases/tags/{tag}")
    if status == 404:
        _, rel = api(token, "POST", f"{API}/releases", body={
            "tag_name": tag, "target_commitish": "main",
            "name": f"LineageOS {version} for {DEVICE} - {date}", "body": notes,
            "make_latest": "false"})
        print(f"Created release {rel['html_url']}")
    else:
        api(token, "PATCH", f"{API}/releases/{rel['id']}",
            body={"body": notes, "make_latest": "false"})
        print(f"Release {tag} exists; updated its notes")

    upload_asset(token, rel, zpath)

    builds = [b for b in read_builds() if b["filename"] != name]
    builds.append(entry)
    builds.sort(key=lambda b: b["datetime"], reverse=True)
    with open(JSON_FILE, "w") as f:
        json.dump({"response": builds}, f, indent=2)
        f.write("\n")

    git = ["git", "-C", HERE]
    subprocess.run(git + ["add", JSON_FILE], check=True)
    if subprocess.run(git + ["diff", "--cached", "--quiet"]).returncode == 0:
        print(f"{os.path.basename(JSON_FILE)} already lists this build")
        return
    msg = f"LOS-{VERSION}: ota: Add {name}"
    if os.environ.get("OTA_COMMIT_TRAILERS"):  # extra lines for the commit
        msg += "\n\n" + os.environ["OTA_COMMIT_TRAILERS"]
    subprocess.run(git + ["commit", "-q", "-m", msg], check=True)
    subprocess.run(git + ["push", "-q", "origin", "HEAD:main"], check=True)
    print(f"Pushed {os.path.basename(JSON_FILE)}; the Updater now offers {name}")


if __name__ == "__main__":
    main()
