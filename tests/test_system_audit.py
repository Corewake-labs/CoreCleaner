"""system_audit: Time Machine findings, parsers and the app list. Pure functions plus a scripted runner;
nothing reads the real machine except where a test says so (none here)."""

import datetime as dt
import os
import plistlib
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "corecleaner" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from corecleaner_lib import system_audit as sa  # noqa: E402

NOW = dt.datetime(2026, 12, 5, 21, 0, tzinfo=dt.timezone.utc)


def prefs(**over):
    d = {
        "DestinationID": "DEST-1", "LastKnownVolumeName": "TimeMachine", "LastKnownEncryptionState": "Encrypted",
        "BytesUsed": 900, "BytesAvailable": 100,
        "SnapshotDates": [dt.datetime(2026, 11, 8, 16, 25), dt.datetime(2026, 12, 5, 18, 25)],
    }
    d.update(over)
    return {"AutoBackup": 1, "AutoBackupInterval": 3600, "RequiresACPower": 0, "Destinations": [d]}


def codes(findings):
    return sorted(f["code"] for f in findings)


class TmPrefs(unittest.TestCase):
    def test_destination_row(self):
        tm = sa.parse_tm_prefs(prefs(), NOW)
        d = tm["destinations"][0]
        self.assertEqual((d["name"], d["free_ratio"], d["backup_count"], d["history_days"]), ("TimeMachine", 0.1, 2, 27))
        self.assertEqual(d["last_backup"], "2026-12-05T18:25:00Z")
        self.assertAlmostEqual(d["backup_age_hours"], 2.6, places=1)
        self.assertEqual((tm["auto_backup"], tm["interval_seconds"]), (True, 3600))

    def test_no_snapshots_and_no_bytes(self):
        d = sa.parse_tm_prefs(prefs(SnapshotDates=[], BytesUsed=None, BytesAvailable=None), NOW)["destinations"][0]
        self.assertEqual((d["last_backup"], d["history_days"], d["free_ratio"]), (None, None, None))


class TmFindings(unittest.TestCase):
    def tm(self, p=None, **extra):
        tm = sa.parse_tm_prefs(p or prefs(), NOW)
        tm.update({"prefs_read": True, "filevault": True, "regenerable_included": []})
        tm["destinations"][0]["shares_disk_with"] = []
        tm.update(extra)
        return tm

    def test_healthy_setup_has_only_the_history_note(self):
        tm = self.tm(prefs(BytesUsed=500, BytesAvailable=500))
        self.assertEqual(codes(sa.tm_findings(tm, {"os_update": 0}, [])), ["tm_history_short"])

    def test_every_warning_fires(self):
        p = prefs(LastKnownEncryptionState="NotEncrypted", BytesUsed=950, BytesAvailable=50,
                  SnapshotDates=[dt.datetime(2026, 1, 1), dt.datetime(2026, 11, 20)])
        p["AutoBackupInterval"] = 86400
        tm = self.tm(p, filevault=False, regenerable_included=[{"path": "~/.rembg/models", "bytes": 2 << 30}])
        tm["destinations"][0]["shares_disk_with"] = ["/Volumes/Data"]
        got = codes(sa.tm_findings(tm, {"os_update": 2}, [{"label": "macOS 27.2.1", "restart": True}]))
        self.assertEqual(got, sorted(["tm_interval", "tm_backup_old", "tm_dest_unencrypted", "tm_dest_low_space",
                                      "tm_dest_shares_disk", "filevault_off", "tm_regenerable_included",
                                      "os_update_staged"]))

    def test_shared_disk_names_the_other_volumes(self):
        tm = self.tm()
        tm["destinations"][0]["shares_disk_with"] = ["/Volumes/A", "/Volumes/B"]
        f = [x for x in sa.tm_findings(tm, {}, []) if x["code"] == "tm_dest_shares_disk"][0]
        self.assertIn("/Volumes/A, /Volumes/B", f["message"])

    def test_unreadable_prefs_is_not_verified_never_no_destination(self):
        tm = sa.parse_tm_prefs({}, NOW)
        tm.update({"prefs_read": False})
        got = codes(sa.tm_findings(tm, {}, []))
        self.assertIn("tm_not_verified", got)
        self.assertNotIn("tm_no_destination", got)

    def test_no_destination_and_auto_off(self):
        tm = sa.parse_tm_prefs({"AutoBackup": 0}, NOW)
        tm["prefs_read"] = True
        self.assertEqual(codes(sa.tm_findings(tm, {}, [])), ["tm_no_destination"])
        tm2 = self.tm(prefs(BytesUsed=1, BytesAvailable=9))
        tm2["auto_backup"] = False
        self.assertIn("tm_auto_off", codes(sa.tm_findings(tm2, {}, [])))
        self.assertNotIn("tm_interval", codes(sa.tm_findings(tm2, {}, [])))  # interval is moot when auto is off


class Parsers(unittest.TestCase):
    def test_destinationinfo(self):
        text = ("====================================================\nName          : TimeMachine\n"
                "Kind          : Local\nMount Point   : /Volumes/TimeMachine\nID            : DEST-1\n"
                "====================================================\nName          : NAS\nKind          : Network\n"
                "ID            : DEST-2\n")
        rows = sa.parse_destinationinfo(text)
        self.assertEqual(rows[0], {"name": "TimeMachine", "kind": "Local", "mount": "/Volumes/TimeMachine", "id": "DEST-1"})
        self.assertEqual((rows[1]["id"], rows[1].get("mount")), ("DEST-2", None))

    def test_snapshots(self):
        text = ("Snapshots for volume group containing disk /:\n"
                "com.apple.TimeMachine.2026-12-04-115534.local (dataless)\n"
                "com.apple.TimeMachine.2026-12-05-134759.local\n"
                "com.apple.os.update-182F06\ncom.apple.os.update-MSUPrepareUpdate\ncom.apple.other.thing\n")
        self.assertEqual(sa.parse_snapshots(text),
                         {"time_machine": ["2026-12-04-115534", "2026-12-05-134759"], "os_update": 2, "other": 1})

    def test_softwareupdate(self):
        text = ("Software Update found the following new or updated software:\n* Label: macOS 27.2.1-26B131\n"
                "\tTitle: macOS 27.2.1, Version: 27.2.1, Size: 3256502KiB, Recommended: YES, Action: restart,\n"
                "* Label: Safari\n\tTitle: Safari, Version: 27.1, Size: 100KiB, Recommended: YES,\n")
        rows = sa.parse_softwareupdate(text)
        self.assertEqual(rows[0], {"label": "macOS 27.2.1-26B131", "title": "macOS 27.2.1", "version": "27.2.1",
                                   "size_bytes": 3256502 * 1024, "restart": True})
        self.assertFalse(rows[1]["restart"])
        self.assertEqual(sa.parse_softwareupdate("No new software available.\n"), [])

    def test_mdls_is_parsed_by_key_not_by_position(self):
        # -raw prints values in mdls' own order; the key=value form is order-proof
        text = 'kMDItemUseCount     = 1257\nkMDItemLastUsedDate = 2026-12-05 20:24:15 +0000\n'
        got = sa.parse_mdls(text)
        self.assertEqual(got["kMDItemLastUsedDate"], "2026-12-05 20:24:15 +0000")
        self.assertEqual(got["kMDItemUseCount"], "1257")
        self.assertIsNone(sa.parse_mdls("kMDItemLastUsedDate = (null)\n")["kMDItemLastUsedDate"])

    def test_physical_disks_follow_apfs_stores(self):
        table = {"disk4s2": {"ParentWholeDisk": "disk4"}, "disk0s2": {"ParentWholeDisk": "disk0"}}
        apfs = {"ParentWholeDisk": "disk5", "APFSPhysicalStores": [{"APFSPhysicalStore": "disk4s2"}]}
        fat = {"ParentWholeDisk": "disk4", "APFSPhysicalStores": None}
        internal = {"ParentWholeDisk": "disk3", "APFSPhysicalStores": [{"APFSPhysicalStore": "disk0s2"}]}
        look = lambda t: table.get(t, {})  # noqa: E731
        self.assertEqual(sa.physical_disks(apfs, look), {"disk4"})  # not the synthesized container disk5
        self.assertEqual(sa.physical_disks(fat, look), {"disk4"})
        self.assertEqual(sa.physical_disks(internal, look), {"disk0"})
        self.assertEqual(sa.physical_disks({}, look), set())

    def test_duplicates_by_bundle_id(self):
        items = [{"path": "/A/Illustrator 2026.app", "bundle_id": "com.adobe.illustrator"},
                 {"path": "/A/Illustrator 2027.app", "bundle_id": "com.adobe.illustrator"},
                 {"path": "/A/Other.app", "bundle_id": "x.other"}, {"path": "/A/NoId.app", "bundle_id": None},
                 {"path": "/A/NoId2.app", "bundle_id": None}]
        self.assertEqual(sa.duplicate_apps(items),
                         [{"bundle_id": "com.adobe.illustrator", "paths": ["/A/Illustrator 2026.app", "/A/Illustrator 2027.app"]}])


class Collectors(unittest.TestCase):
    """Scripted runner: no real tmutil, diskutil, du or mdls."""

    def setUp(self):
        self.home = os.path.realpath(tempfile.mkdtemp(prefix="corecleaner-test-"))
        self.addCleanup(__import__("shutil").rmtree, self.home, True)

    def runner(self, table):
        def run(argv, _timeout):
            for key, val in table.items():
                if " ".join(argv).startswith(key):
                    return val(argv) if callable(val) else val
            return 1, ""
        return run

    def test_prefs_fall_back_to_defaults_export_when_tcc_blocks_the_file(self):
        body = plistlib.dumps(prefs()).decode()
        run = self.runner({"defaults export": (0, body)})
        with mock.patch("builtins.open", side_effect=PermissionError(1, "Operation not permitted")):
            got = sa._read_tm_prefs(run)
        self.assertEqual(got["Destinations"][0]["DestinationID"], "DEST-1")

    def test_prefs_unreadable_everywhere_is_none(self):
        with mock.patch("builtins.open", side_effect=PermissionError(1, "no")):
            self.assertIsNone(sa._read_tm_prefs(self.runner({})))

    def test_regenerable_included_only_when_big_and_not_excluded(self):
        for rel in (".rembg/models", ".cache/uv", ".cache/pip"):
            os.makedirs(os.path.join(self.home, rel))
        os.symlink(os.path.join(self.home, ".cache/pip"), os.path.join(self.home, ".cache/torch"))
        sizes = {".rembg/models": 2 << 30, ".cache/uv": 3 << 30, ".cache/pip": 1024}

        def isexcluded(argv):
            return 0, ("[Excluded]  " if argv[-1].endswith(".cache/uv") else "[Included]  ") + argv[-1]

        def du(argv):
            rel = os.path.relpath(argv[-1], self.home)
            return 0, "%d\t%s" % (sizes.get(rel, 0) // 1024, argv[-1])
        run = self.runner({"tmutil isexcluded": isexcluded, "du -sk": du, "tmutil destinationinfo": (0, ""),
                           "fdesetup status": (0, "FileVault is On.\n")})
        with mock.patch.object(sa, "_read_tm_prefs", return_value=prefs()), \
                mock.patch.object(sa.platform_info, "_mounts", return_value=[]):
            tm = sa._time_machine(run, NOW, self.home)
        self.assertEqual(tm["regenerable_included"], [{"path": "~/.rembg/models", "bytes": 2 << 30}])
        self.assertIs(tm["filevault"], True)
        self.assertTrue(tm["prefs_read"])

    def test_shares_disk_with_lists_other_volumes_on_the_same_physical_disk(self):
        info = {
            "/Volumes/TimeMachine": {"ParentWholeDisk": "disk5", "APFSPhysicalStores": [{"APFSPhysicalStore": "disk4s2"}]},
            "/Volumes/Data": {"ParentWholeDisk": "disk5", "APFSPhysicalStores": [{"APFSPhysicalStore": "disk4s2"}]},
            "/Volumes/Other": {"ParentWholeDisk": "disk6", "APFSPhysicalStores": [{"APFSPhysicalStore": "disk7s2"}]},
            "disk4s2": {"ParentWholeDisk": "disk4"}, "disk7s2": {"ParentWholeDisk": "disk7"},
        }

        def diskutil(argv):
            return (0, plistlib.dumps(info[argv[-1]]).decode()) if argv[-1] in info else (1, "")
        dest = "====\nName : TimeMachine\nKind : Local\nMount Point : /Volumes/TimeMachine\nID : DEST-1\n"
        run = self.runner({"diskutil info": diskutil, "tmutil destinationinfo": (0, dest), "fdesetup": (0, "FileVault is Off.")})
        mounts = [{"mount": m} for m in ("/", "/Volumes/TimeMachine", "/Volumes/Data", "/Volumes/Other",
                                          "/Volumes/.timemachine/x/2026.backup")]
        with mock.patch.object(sa, "_read_tm_prefs", return_value=prefs()), \
                mock.patch.object(sa.platform_info, "_mounts", return_value=mounts):
            tm = sa._time_machine(run, NOW, self.home)
        d = tm["destinations"][0]
        self.assertEqual((d["mount"], d["physical_disks"], d["shares_disk_with"]),
                         ("/Volumes/TimeMachine", ["disk4"], ["/Volumes/Data"]))
        self.assertIs(tm["filevault"], False)

    def test_apps_walk_suite_folders_and_never_offer(self):
        apps = Path(self.home) / "Applications"
        for rel, bid in (("Solo.app", "x.solo"), ("Suite 2026/Tool.app", "x.tool"), ("Suite 2027/Tool.app", "x.tool")):
            (apps / rel / "Contents").mkdir(parents=True)
            with open(apps / rel / "Contents" / "Info.plist", "wb") as fh:
                plistlib.dump({"CFBundleIdentifier": bid, "CFBundleShortVersionString": "1"}, fh)
        run = self.runner({"mdls": (0, "kMDItemLastUsedDate = (null)\nkMDItemUseCount = (null)\n"), "du -sk": (0, "8\tx")})
        real_listdir = os.listdir

        def listdir(p):
            if p in ("/Applications", "/Applications/Utilities"):
                raise OSError("not in this test")
            return real_listdir(p)
        with mock.patch.object(sa.os, "listdir", side_effect=listdir):
            got = sa._apps(run, self.home)
        self.assertEqual(sorted(i["path"] for i in got["items"]),
                         ["~/Applications/Solo.app", "~/Applications/Suite 2026/Tool.app", "~/Applications/Suite 2027/Tool.app"])
        self.assertEqual(got["duplicates"][0]["bundle_id"], "x.tool")
        self.assertIn("Never offer an app", got["note"])
        self.assertTrue(all("action" not in i for i in got["items"]))

    def test_app_support_caches_takes_cache_folders_not_user_data(self):
        base = Path(self.home) / "Library" / "Application Support"
        for rel in ("Notion/Partitions/notion/Cache", "Notion/Partitions/notion/IndexedDB", "Slack/Code Cache",
                    "Slack/Service Worker/CacheStorage", "Slack/Local Storage", "Cursor/User", "Cursor/CachedData",
                    "Odd/Cachet"):
            (base / rel).mkdir(parents=True)
        os.symlink(base / "Slack" / "Code Cache", base / "Odd" / "GPUCache")  # a symlink is never followed
        got = sa.app_support_caches(self.home)
        self.assertEqual(sorted(got), sorted([
            "Library/Application Support/Notion/Partitions/notion/Cache",
            "Library/Application Support/Slack/Code Cache",
            "Library/Application Support/Slack/Service Worker/CacheStorage",
        ]))  # Cursor/CachedData is already in REGENERABLE: listed once

    def test_run_is_macos_only(self):
        with mock.patch.object(sa.platform_info, "os_kind", return_value="linux"):
            self.assertEqual(sa.run(types.SimpleNamespace())["supported"], False)


if __name__ == "__main__":
    unittest.main()
