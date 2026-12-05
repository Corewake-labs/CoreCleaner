"""system: read-only audit of how the OS is set up around the disk (macOS; other OSes return supported:false).

run(args) -> {"supported", "os", "time_machine", "local_snapshots", "os_update", "apps", "findings"}
  time_machine: {"auto_backup", "interval_seconds", "requires_ac_power", "destinations": [...], "filevault",
                 "regenerable_included": [{"path", "bytes"}]}
    destination: {"id", "name", "kind", "mount", "encryption", "bytes_used", "bytes_available", "free_ratio",
                  "last_backup", "backup_age_hours", "oldest_backup", "history_days", "backup_count",
                  "physical_disks", "shares_disk_with": [mount, ...]}
  local_snapshots: {"time_machine": [dates], "os_update": int, "other": int}
  os_update: {"checked": bool, "pending": [{"label", "title", "version", "size_bytes", "restart"}]}
  apps: {"items": [{"app", "path", "bundle_id", "version", "bytes", "last_used", "use_count"}],
         "duplicates": [{"bundle_id", "paths"}], "setup_date", "note"}
  findings: [{"code", "severity" (warn|info), "message", "evidence"}]

Nothing here writes, deletes or changes a setting. Apps are LIST ONLY: Spotlight last-use dates are unreliable
(an app used through a phone, a browser or a helper leaves no record; a migration resets them; updaters touch
files), so no app is ever offered for removal from this list; the user names what goes.
"""

import datetime as _dt
import os
import plistlib
import re
import subprocess
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from . import platform_info

TM_PREFS = "/Library/Preferences/com.apple.TimeMachine.plist"
SETUP_DONE = "/var/db/.AppleSetupDone"
DEFAULT_INTERVAL_S = 3600
BACKUP_OLD_HOURS = 7 * 24
LOW_FREE_RATIO = 0.10
SHORT_HISTORY_DAYS = 90
MIN_REGEN_BYTES = 100 * 1024 * 1024
CMD_TIMEOUT_S = 120
APPS_NOTE = (
    "List only. Spotlight last-use dates are unreliable: apps used through a phone, a browser or a helper leave no "
    "record, a migration or reinstall resets them (see setup_date), and updaters touch files. Never offer an app "
    "for removal from this list; the user names what goes."
)

# Folders a tool or app downloads again on its own (relative to HOME). Reported when present, at least
# MIN_REGEN_BYTES, and not excluded from Time Machine. Never excluded by corecleaner: the user decides.
REGENERABLE = (
    "Library/Caches", ".cache/uv", ".cache/pip", ".cache/puppeteer", ".cache/ms-playwright", ".cache/huggingface",
    ".cache/torch", ".cache/whisper", ".cache/codex-runtimes", ".bun/install/cache", ".npm/_cacache",
    "Library/pnpm/store", ".local/share/pnpm/store", "go/pkg/mod", ".cargo/registry", ".rustup/toolchains",
    ".gradle/caches", ".m2/repository", ".ollama/models", ".lmstudio/models", ".rembg/models",
    "Library/Developer/Xcode/DerivedData", "Library/Developer/CoreSimulator/Caches",
    "Library/Application Support/Claude/vm_bundles", "Library/Application Support/Claude/Cache",
    "Library/Application Support/Claude/claude-code", "Library/Application Support/Claude/claude-code-vm",
    ".local/share/claude", ".local/share/cursor-agent", "Library/Application Support/Cursor/CachedData",
    "Library/Application Support/Cursor/Cache", "Library/Application Support/Google/GoogleUpdater",
    "Library/Application Support/MacWhisper/models",
)

# Chromium/Electron cache folders inside an app's own folder (Application Support/<app>/<name>, and per
# partition Application Support/<app>/Partitions/<p>/<name>): the app rebuilds them; user data sits beside them.
APP_CACHE_NAMES = ("Cache", "Code Cache", "GPUCache", "CachedData", "ShaderCache", "DawnCache", "DawnGraphiteCache",
                   "DawnWebGPUCache", "GrShaderCache", "Service Worker/CacheStorage")

Runner = Callable[[List[str], float], Tuple[int, str]]


def app_support_caches(home: str) -> List[str]:
    """HOME-relative cache folders of apps under ~/Library/Application Support (see APP_CACHE_NAMES)."""
    base = os.path.join("Library", "Application Support")
    out: List[str] = []
    try:
        apps = sorted(os.listdir(os.path.join(home, base)))
    except OSError:
        return out
    for app in apps:
        roots = [os.path.join(base, app)]
        try:
            roots += [os.path.join(base, app, "Partitions", p) for p in sorted(os.listdir(os.path.join(home, base, app, "Partitions")))]
        except OSError:
            pass
        for root in roots:
            out += [os.path.join(root, n) for n in APP_CACHE_NAMES
                    if os.path.isdir(os.path.join(home, root, n)) and not os.path.islink(os.path.join(home, root, n))]
    return [p for p in out if p not in REGENERABLE]


def _cmd(argv: List[str], timeout: float = CMD_TIMEOUT_S) -> Tuple[int, str]:
    try:
        proc = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=timeout, env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.SubprocessError):
        return 127, ""
    return proc.returncode, proc.stdout.decode("utf-8", "replace")


def _finding(code: str, severity: str, message: str, **evidence: Any) -> Dict[str, Any]:
    return {"code": code, "severity": severity, "message": message, "evidence": evidence}


def _iso(value: Any) -> Optional[str]:
    if isinstance(value, _dt.datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=_dt.timezone.utc)
        return value.astimezone(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return None


def _as_utc(value: _dt.datetime) -> _dt.datetime:
    return value if value.tzinfo else value.replace(tzinfo=_dt.timezone.utc)


# ---------------------------------------------------------------- parsers (pure)

def parse_tm_prefs(prefs: Dict[str, Any], now: _dt.datetime) -> Dict[str, Any]:
    """The Time Machine preferences plist (as a dict) to settings plus one row per destination."""
    dests = []
    for d in prefs.get("Destinations") or []:
        snaps = sorted(_as_utc(x) for x in d.get("SnapshotDates") or [] if isinstance(x, _dt.datetime))
        used, avail = d.get("BytesUsed"), d.get("BytesAvailable")
        total = (used or 0) + (avail or 0)
        last = snaps[-1] if snaps else None
        dests.append({
            "id": d.get("DestinationID"),
            "name": d.get("LastKnownVolumeName"),
            "encryption": d.get("LastKnownEncryptionState"),
            "bytes_used": used,
            "bytes_available": avail,
            "free_ratio": round(avail / total, 4) if avail is not None and total > 0 else None,
            "last_backup": _iso(last),
            "backup_age_hours": round((now - last).total_seconds() / 3600, 1) if last else None,
            "oldest_backup": _iso(snaps[0]) if snaps else None,
            "history_days": (now - snaps[0]).days if snaps else None,
            "backup_count": len(snaps),
        })
    return {
        "auto_backup": bool(prefs.get("AutoBackup", False)),
        "interval_seconds": prefs.get("AutoBackupInterval"),
        "requires_ac_power": prefs.get("RequiresACPower"),
        "destinations": dests,
    }


def parse_destinationinfo(text: str) -> List[Dict[str, Optional[str]]]:
    """`tmutil destinationinfo` blocks to [{"name", "kind", "mount", "id"}]."""
    rows: List[Dict[str, Optional[str]]] = []
    cur: Dict[str, Optional[str]] = {}
    keys = {"Name": "name", "Kind": "kind", "Mount Point": "mount", "ID": "id"}
    for line in text.splitlines():
        if line.startswith("===="):
            if cur:
                rows.append(cur)
            cur = {}
            continue
        key, sep, val = line.partition(":")
        if sep and key.strip() in keys:
            cur[keys[key.strip()]] = val.strip()
    if cur:
        rows.append(cur)
    return rows


def parse_snapshots(text: str) -> Dict[str, Any]:
    tm = re.findall(r"com\.apple\.TimeMachine\.(\d{4}-\d{2}-\d{2}-\d{6})\.local", text)
    names = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("com.apple.")]
    os_update = sum(1 for n in names if n.startswith("com.apple.os.update-"))
    return {"time_machine": tm, "os_update": os_update, "other": len(names) - len(tm) - os_update}


def parse_softwareupdate(text: str) -> List[Dict[str, Any]]:
    out = []
    for m in re.finditer(r"\* Label: (?P<label>.+)\n\s*(?P<body>.+)", text):
        body = m.group("body")
        size = re.search(r"Size: (\d+)KiB", body)
        title = re.search(r"Title: ([^,]+)", body)
        ver = re.search(r"Version: ([^,]+)", body)
        out.append({
            "label": m.group("label").strip(),
            "title": title.group(1).strip() if title else None,
            "version": ver.group(1).strip() if ver else None,
            "size_bytes": int(size.group(1)) * 1024 if size else None,
            "restart": "Action: restart" in body,
        })
    return out


def parse_mdls(text: str) -> Dict[str, Optional[str]]:
    """`mdls -name A -name B path` (not -raw: -raw prints values in its own order, not the order asked)."""
    out: Dict[str, Optional[str]] = {}
    for line in text.splitlines():
        key, sep, val = line.partition("=")
        if sep:
            val = val.strip().strip('"')
            out[key.strip()] = None if val == "(null)" else val
    return out


def physical_disks(info: Dict[str, Any], lookup: Callable[[str], Dict[str, Any]]) -> Set[str]:
    """Whole physical disks under a volume: an APFS volume sits on its container's physical stores."""
    stores = [s.get("APFSPhysicalStore") for s in info.get("APFSPhysicalStores") or [] if isinstance(s, dict)]
    disks = {lookup(s).get("ParentWholeDisk") for s in stores if s}
    if not stores and info.get("ParentWholeDisk"):
        disks.add(info.get("ParentWholeDisk"))
    return {d for d in disks if d}


def duplicate_apps(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by_id: Dict[str, List[str]] = {}
    for it in items:
        if it.get("bundle_id"):
            by_id.setdefault(it["bundle_id"], []).append(it["path"])
    return [{"bundle_id": b, "paths": sorted(p)} for b, p in sorted(by_id.items()) if len(p) > 1]


def tm_findings(tm: Dict[str, Any], snapshots: Dict[str, Any], pending: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    f: List[Dict[str, Any]] = []
    dests = tm.get("destinations") or []
    if tm.get("prefs_read") is False:
        f.append(_finding("tm_not_verified", "warn", "Time Machine settings could not be read: not verified."))
    elif not dests:
        f.append(_finding("tm_no_destination", "warn", "Time Machine has no backup disk."))
    elif not tm.get("auto_backup"):
        f.append(_finding("tm_auto_off", "warn", "Automatic backups are off: a backup happens only when started by hand."))
    interval = tm.get("interval_seconds")
    if dests and tm.get("auto_backup") and isinstance(interval, int) and interval != DEFAULT_INTERVAL_S:
        f.append(_finding("tm_interval", "info", "Automatic backups run every %g h (macOS default: 1 h)." % (interval / 3600),
                          interval_seconds=interval))
    for d in dests:
        label = d.get("name") or d.get("id")
        age = d.get("backup_age_hours")
        if age is not None and age > BACKUP_OLD_HOURS:
            f.append(_finding("tm_backup_old", "warn", "Last backup to %s is %d days old." % (label, age // 24), destination=label))
        if d.get("encryption") and d["encryption"] != "Encrypted":
            f.append(_finding("tm_dest_unencrypted", "warn", "Backup disk %s is not encrypted." % label, destination=label))
        ratio = d.get("free_ratio")
        if ratio is not None and ratio < LOW_FREE_RATIO:
            f.append(_finding("tm_dest_low_space", "warn",
                              "Backup disk %s is %d%% full; Time Machine deletes the oldest backups to make room."
                              % (label, round((1 - ratio) * 100)), destination=label, free_ratio=ratio))
        hist = d.get("history_days")
        if hist is not None and hist < SHORT_HISTORY_DAYS:
            f.append(_finding("tm_history_short", "info", "Oldest backup on %s is %d days old." % (label, hist),
                              destination=label, history_days=hist))
        if d.get("shares_disk_with"):
            f.append(_finding("tm_dest_shares_disk", "warn",
                              "Backup disk %s is the same physical disk as %s: if that disk fails, the backup and that "
                              "data are lost together." % (label, ", ".join(d["shares_disk_with"])),
                              destination=label, shares_disk_with=d["shares_disk_with"]))
    if tm.get("filevault") is False:
        f.append(_finding("filevault_off", "warn", "FileVault is off: anyone holding this Mac can read the internal disk."))
    regen = tm.get("regenerable_included") or []
    if dests and regen:
        f.append(_finding("tm_regenerable_included", "info",
                          "%d folder(s) that tools download again are in the backup (%d bytes)."
                          % (len(regen), sum(r.get("bytes") or 0 for r in regen)),
                          folders=regen, command="tmutil addexclusion <folder>  (sticky, reversible with removeexclusion)"))
    if snapshots.get("os_update"):
        restart = [p["label"] for p in pending if p.get("restart")]
        f.append(_finding("os_update_staged", "info",
                          "%d macOS update snapshot(s) hold space until the update installs and the Mac restarts."
                          % snapshots["os_update"], pending_updates=restart))
    return f


# ---------------------------------------------------------------- collectors (read the machine)

def _diskutil(target: str, run: Runner) -> Dict[str, Any]:
    rc, out = run(["diskutil", "info", "-plist", target], 30.0)
    if rc != 0:
        return {}
    try:
        return plistlib.loads(out.encode("utf-8"))
    except Exception:
        return {}


def _size(path: str, run: Runner) -> Optional[int]:
    rc, out = run(["du", "-sk", path], 120.0)
    try:
        return int(out.split()[0]) * 1024 if rc == 0 else None
    except (IndexError, ValueError):
        return None


def _excluded(path: str, run: Runner) -> Optional[bool]:
    _rc, out = run(["tmutil", "isexcluded", path], 20.0)
    if "[Excluded]" in out:
        return True
    if "[Included]" in out:
        return False
    return None


def _read_tm_prefs(run: Runner) -> Optional[Dict[str, Any]]:
    """The file is TCC-protected (Operation not permitted without Full Disk Access); `defaults export` reads it
    through cfprefsd. None = could not read: reported as not verified, never as "no backup disk"."""
    try:
        with open(TM_PREFS, "rb") as fh:
            return plistlib.load(fh)
    except (OSError, plistlib.InvalidFileException, ValueError):
        pass
    rc, out = run(["defaults", "export", TM_PREFS[:-len(".plist")], "-"], 20.0)
    if rc != 0:
        return None
    try:
        return plistlib.loads(out.encode("utf-8"))
    except Exception:
        return None


def _time_machine(run: Runner, now: _dt.datetime, home: str) -> Dict[str, Any]:
    prefs = _read_tm_prefs(run)
    tm = parse_tm_prefs(prefs or {}, now)
    tm["prefs_read"] = prefs is not None
    rc, text = run(["tmutil", "destinationinfo"], 30.0)
    info_rows = parse_destinationinfo(text) if rc == 0 else []
    cache: Dict[str, Dict[str, Any]] = {}

    def lookup(target: str) -> Dict[str, Any]:
        if target not in cache:
            cache[target] = _diskutil(target, run)
        return cache[target]

    mounts = [m["mount"] for m in platform_info._mounts()
              if m["mount"].startswith("/Volumes/") and "TimeMachine." not in m["mount"] and "/.timemachine" not in m["mount"]]
    for d in tm["destinations"]:
        row = next((r for r in info_rows if r.get("id") == d.get("id")), {})
        d.update({"kind": row.get("kind"), "mount": row.get("mount")})
        d["physical_disks"], d["shares_disk_with"] = [], []
        if d["mount"]:
            mine = physical_disks(lookup(d["mount"]), lookup)
            d["physical_disks"] = sorted(mine)
            d["shares_disk_with"] = sorted(m for m in mounts if m != d["mount"] and mine & physical_disks(lookup(m), lookup))
    _rc, fv = run(["fdesetup", "status"], 20.0)
    tm["filevault"] = True if "FileVault is On" in fv else (False if "FileVault is Off" in fv else None)
    regen = []
    for rel in REGENERABLE + tuple(app_support_caches(home)):
        path = os.path.join(home, rel)
        if os.path.isdir(path) and not os.path.islink(path) and _excluded(path, run) is False:
            size = _size(path, run)
            if size is not None and size >= MIN_REGEN_BYTES:
                regen.append({"path": "~/" + rel, "bytes": size})
    tm["regenerable_included"] = sorted(regen, key=lambda r: -r["bytes"])
    return tm


def _app_paths(home: str) -> List[str]:
    paths = []
    for base in ("/Applications", "/Applications/Utilities", os.path.join(home, "Applications")):
        try:
            names = sorted(os.listdir(base))
        except OSError:
            continue
        for name in names:
            p = os.path.join(base, name)
            if name.endswith(".app"):
                paths.append(p)
            elif os.path.isdir(p) and not os.path.islink(p) and p != "/Applications/Utilities":
                try:  # one level into a suite folder (Adobe, Microsoft, Chrome Apps ...)
                    paths.extend(os.path.join(p, s) for s in sorted(os.listdir(p)) if s.endswith(".app"))
                except OSError:
                    pass
    return paths


def _apps(run: Runner, home: str) -> Dict[str, Any]:
    items = []
    for p in _app_paths(home):
        try:
            with open(os.path.join(p, "Contents", "Info.plist"), "rb") as fh:
                info = plistlib.load(fh)
        except Exception:
            info = {}
        rc, md = run(["mdls", "-name", "kMDItemLastUsedDate", "-name", "kMDItemUseCount", p], 20.0)
        meta = parse_mdls(md) if rc == 0 else {}
        items.append({
            "app": os.path.basename(p), "path": p.replace(home, "~", 1) if p.startswith(home + os.sep) else p,
            "bundle_id": info.get("CFBundleIdentifier"), "version": info.get("CFBundleShortVersionString"),
            "bytes": _size(p, run), "last_used": meta.get("kMDItemLastUsedDate"), "use_count": meta.get("kMDItemUseCount"),
        })
    items.sort(key=lambda r: (r["last_used"] or "", r["app"].lower()))
    try:
        setup = _dt.datetime.fromtimestamp(os.stat(SETUP_DONE).st_mtime, _dt.timezone.utc).strftime("%Y-%m-%d")
    except OSError:
        setup = None
    return {"items": items, "duplicates": duplicate_apps(items), "setup_date": setup, "note": APPS_NOTE}


def run(args, runner: Runner = _cmd) -> Dict[str, Any]:
    kind = platform_info.os_kind()
    if kind != "macos":
        return {"supported": False, "os": kind, "note": "system audit is macOS only for now"}
    now = _dt.datetime.now(_dt.timezone.utc)
    home = os.path.expanduser("~")
    tm = _time_machine(runner, now, home)
    rc, snap_text = runner(["tmutil", "listlocalsnapshots", "/"], 30.0)
    snapshots = parse_snapshots(snap_text if rc == 0 else "")
    pending: List[Dict[str, Any]] = []
    checked = not getattr(args, "no_network", False)
    if checked:
        rc, su = runner(["softwareupdate", "--list"], 120.0)
        pending = parse_softwareupdate(su) if rc == 0 else []
        checked = rc == 0
    apps = None if getattr(args, "no_apps", False) else _apps(runner, home)
    findings = tm_findings(tm, snapshots, pending)
    if apps and apps["duplicates"]:
        findings.append(_finding("app_duplicate_install", "info",
                                 "%d app(s) installed more than once (same bundle id, e.g. an old version kept beside "
                                 "the new one)." % len(apps["duplicates"]), duplicates=apps["duplicates"]))
    return {"supported": True, "os": kind, "time_machine": tm, "local_snapshots": snapshots,
            "os_update": {"checked": checked, "pending": pending}, "apps": apps, "findings": findings}
