# macOS: what the system holds and how it is set up

Read at step 12, before saying anything about Time Machine snapshots, Chrome clone folders or a `CT system` finding. `CT` is defined in SKILL.md.

## What the system holds
Say it in plain words, without alarm.
- Time Machine takes a local snapshot of the internal disk before each backup, even when backups go to an external disk. It cannot be turned off (there is no `tmutil disablelocal` on APFS macOS). macOS manages them: kept about 24 h, marked purgeable, deleted on its own when an app needs space; Finder counts that space as available. After a day of heavy changes they can hold tens of GB. No tool reports their size; the only measure is free space before and after deleting them.
- Only when the user wants the space now: print `tmutil deletelocalsnapshots <date>` for every Time Machine snapshot except the newest (the next backup compares against it; deleting it too makes that backup slow), or `tmutil deletelocalsnapshots /` for all (no admin needed on current macOS). Tips if it bothers them: keep the backup disk connected so backups finish; set backups to daily or manual (System Settings > General > Time Machine > Options).
- They cannot be moved to the backup disk: a snapshot lives in the same APFS container as its volume, and no setting caps their size. The only structural fix is a separate APFS volume, not backed up by Time Machine, for big churning data (that volume then needs its own backup). Exclusions do not apply to local snapshots.
- Chrome `*code_sign_clone` folders: a reboot frees them. Chrome removes the clone of a run when it quits normally, but clones left over from earlier runs stay until the Mac restarts, so never promise that quitting is enough. Hundreds of clones share blocks with each other and the installed app: the inventory counts one copy, the sum is only `evidence.apparent_upper_bound`.
- `macOS Install Data` and `.adobeTemp` are installer leftovers their owners clear.

## How the system is set up (`CT system`)
Read-only; `--no-network` skips `softwareupdate --list`, `--no-apps` skips the app list. Report every `findings` row in plain words, `warn` first; never change a setting.

| Code | Meaning and what to say |
|---|---|
| `tm_not_verified` | settings unreadable: say "not verified", never "no backup" |
| `tm_no_destination`, `tm_auto_off`, `tm_interval`, `tm_backup_old`, `tm_dest_unencrypted`, `tm_dest_low_space`, `tm_history_short`, `filevault_off` | report the finding as printed |
| `tm_dest_shares_disk` | the backup sits on the same physical disk as other data: one failure loses both |
| `tm_regenerable_included` | folders a tool downloads again are in the backup. On a yes, the user or you run `tmutil addexclusion <folder>` per folder, reversible with `removeexclusion`. A bundle in `/Applications` may refuse it with Error -20 (App Management), and `-p` fixed-path exclusion needs Full Disk Access for the terminal even as admin: point the user to System Settings > General > Time Machine > Options instead |
| `os_update_staged` | a restart installs the update and frees its snapshots |
| `app_duplicate_install` | same bundle id twice, usually an old version kept beside the new one |

## Installed apps
`apps.items` is LIST ONLY. Spotlight last-use dates lie (phone, browser and helper use leave no record; a migration resets them, see `apps.setup_date`; updaters touch files). Never suggest removing an app from its date; show the list when asked and let the user name what goes. This tool never moves an app (no plan lists one, `trash` takes plan ids only, `/Applications` is on the deny list): when the user names one to remove, they drag it to the Trash in Finder themselves; a suite with its own uninstaller (Adobe, Microsoft) is removed by that uninstaller, by the user.
