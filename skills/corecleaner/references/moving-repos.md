# Move big idle repos to an external disk

Only when the user asks for it ("which repos are biggest", "move old repos to the HD"); never part of the cleanup flow. `CT` is defined in SKILL.md; its Hard rules apply here too.

R1. `CT repos` (read-only; background). Show the rows: `display`, `bytes`, `node_modules_bytes`, `idle_days`, `offered`, `blockers`, `cited_by`. Keep `repos_file`. Idle under 45 days (`--min-days N`) = listed, never offered.
R2. Two AskUserQuestion rounds (text-only host: numbered questions, then stop and wait): the folder on the external disk (macOS: `/Volumes/<disk>/Repos-arquivados`) and whether to publish unpublished branches as tags first; on yes, the exact remote owners allowed to receive them. No answer = nothing is pushed. Never build the owner list from the remotes you see.
R3. `CT migrate-plan --repos <repos_file> --to <folder>`. Exit 45 = folder refused (same device as HOME, inside HOME, synced, deny list, FAT32/exFAT, read-only, network): report `error.message`, ask for another. Exit 44 = no room for any idle repo. Group 3 rows carry `deny`: show, never offer.
R4. Ask with `batches` as printed ("Move it to the disk" or "Keep it here"). `--ids` only from explicit "Move" answers.
R5. Dry run: `CT migrate --plan <plan_file> --ids id1,id2 [--push-owners a,b]`. Show per item the tags it would push, `where` and the copy size. Ask to confirm.
R6. Same command with `--apply`. Per item: re-check, push `arquivo-YYYY-MM-DD/<branch>` tags (confirmed with `ls-remote`), copy everything but a `node_modules` an install rebuilds, verify by sha256 plus `git fsck` and `git status`, write the manifest, update INDEX.md, re-read the original, then move it to the Trash. `ok` = copied, verified, original in the Trash. `copied` = verified copy, original stays. `failed`/`deny` = nothing moved. Never retry by hand (no `rm`, `mv`, `cp`, `rsync`, `git push`).
R7. Report `moved_bytes`, `run_id` (`undo` brings originals back; the copy stays), each repo's `where`, and that the Trash holds the originals.

Pushes go only to remotes whose every push URL has an owner in `--push-owners` (bare name = github.com; `host/owner`; `local/<folder>` for a path on disk); never a `sec/*` branch, one a note marks "never push / nunca sobe / local-only", or a branch carrying their commits. Uncommitted work and stashes live only in the copy, and INDEX.md says so.

INDEX.md: one table per destination folder ("# Repos arquivados (CoreCleaner)", Repo | MB | Origem | Onde mais existe | Data | Manifesto), one row per repo, replaced on a re-move, rewritten through a temp file. "Onde mais existe": "enviado e conferido", "limpo no GitHub", "só no HD (sem remoto)" or "pendência não enviada: <motivo>".
