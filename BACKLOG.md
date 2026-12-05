# BACKLOG

<!-- backlog: semente -->
<!-- Seed level: the Vibeguide card grammar with no gateway scripts. Upgrade to `solo` through the method's ADOPT.md; no card needs rewriting. -->

**RESULTADO ATIVO:** Agora você consegue: achar o espaço em disco que agentes de código deixam para trás e limpar só o que você aprovar, com tudo indo para a Lixeira.

**ESTADO:** parado · último commit em 2026-10-22 (docs: pitfall log for the CI noise) · 0 arquivos alterados sem commit

## Rules

- Single queue: every work item lives in this file. An item never moves to another file, it changes status.
- Master line: `### IT-NNN [status] Título · #tags`. Title in plain Portuguese, the technical handle in backticks. Id is sequential and never reused; next id: `rg -o 'IT-[0-9]{3}' BACKLOG.md | sort -u | tail -1`.
- Status (closed set): `explorar` (idea, waits for an owner decision) · `backlog` (accepted, not ready) · `pronto` (has Objetivo and Verify, the only status work is picked from) · `fazendo` (one owner on the line: `· @session`) · `revisar` · `feito` · `adiado` · `bloqueado` · `descartado`.
- A card becomes `pronto` only with `Objetivo:` (one sentence, observable behavior) and `Verify:` (a list, one `- [ ] V1 …` per check). No Verify, no closing.
- `feito` carries date and citable proof (commit SHA, URL, command and exit code). `feito` never reopens: a change on delivered work is a new card with `continua IT-NNN`.
- `adiado`, `bloqueado` and `descartado` carry one line saying why (and, for `bloqueado`, what is awaited and from whom).
- Work found outside the current card becomes an `[adiado]` line tagged `#limpeza` or `#correcao`, never a mention in chat.
- `ESTADO:` is one line the agent rewrites when it stops: what it is doing · what comes next. The owner reads it, never writes it.
- Over about 200 lines of live queue, or when agents run unattended: upgrade to `solo`.

## Fila

### IT-001 [adiado] Rodar a suíte e um fluxo real em Windows (VM ou CI `windows-latest`) · #correcao
motivo: Recycle Bin (`Shell.Application`, MaxCapacity, NukeOnDelete) só foi simulado
onde: `skills/corecleaner/scripts/corecleaner_lib/trash.py`
tag herdada: #antes-do-lancamento

### IT-002 [adiado] Parser do `dua` nunca viu saída real: rodar `bootstrap --yes` num Mac de teste e conferir contra `dua aggregate -f bytes` 2.46.0 · #correcao
motivo: dua não instalado aqui
onde: `corecleaner_lib/scan.py`
tag herdada: #antes-do-lancamento

### IT-003 [adiado] `allowed-tools` do SKILL.md: conferir que o matcher do Claude Code pré-aprova `check`/`free` com o caminho fixado · #correcao
motivo: o BACKLOG.md anterior marcava [adiado] sem dizer o motivo
onde: `skills/corecleaner/SKILL.md`
tag herdada: #antes-do-lancamento

### IT-009 [adiado] Windows verde: o job `windows-beta` roda só à mão e falha em ~140 testes · #antes-do-lancamento
motivo: beta, nunca rodado em Windows real
onde: `.github/workflows/ci.yml`

## Arquivo

### IT-004 [feito] LACUNA engana em scan parcial (`--roots`): rotular "parcial" quando as raízes não cobrem o volume · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/scan.py`

### IT-005 [feito] `trash` sai com 0 mesmo com DENY por item: o agente precisa ler cada status; considerar exit ≠ 0 quando algum item for negado · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/trash.py`

### IT-006 [feito] Linux: `undo` deixa `.trashinfo` órfão · #limpeza
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/trash.py`

### IT-007 [feito] `.git` aninhado dentro de pasta enviada à Lixeira só é arquivado no topo (submódulo/worktree hoje é recusado) · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/archive.py`

### IT-008 [feito] CI enxuto: 2 jobs (macOS 3.13, Linux 3.9) só quando muda código ou teste · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: 7 falhas de ambiente corrigidas (check criava a pasta de estado no Linux, Lixeira falsa no layout macOS, lock do git sumindo no meio do walk, teste que exigia rg)
onde: `.github/workflows/ci.yml`

### IT-010 [feito] "possibly cited" casa nome genérico (`mine`, `theirs`) num `.log` qualquer · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: 6 pastas de 80 KB foram para o grupo 2 por um log do Chrome
onde: `corecleaner_lib/inventory.py` (`_apply_refs`, índice `tail`)

### IT-011 [feito] Sobras de `mktemp -d` de agentes revisores (`$TMPDIR/tmp.*/mine|theirs`, `ct-t4-*`) aparecem como candidatos: conferir se alguma vem da suíte e limpar no `tearDown` · #limpeza
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `tests/`

### IT-012 [feito] Worktree com trabalho só local (branch nunca publicada de propósito) não ganha `keep_note` · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: hoje depende do git dizer "não publicado", sem nota do dono
onde: `corecleaner_lib/inventory.py`

### IT-013 [feito] LACUNA de ~160 GB no Mac do dono: rotular a parte fora das raízes · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: parte é outro volume APFS e `/private`, não lido pelo scan de HOME
onde: `corecleaner_lib/scan.py`

### IT-014 [feito] `ask` monta no grupo 2 um "Lixeira em todos (N)" que mistura histórico, clones, mídia e caches: separar por categoria no próprio `ask` · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: hoje é regra no SKILL.md
onde: `corecleaner_lib/ask.py`
tag herdada: #antes-do-lancamento

### IT-015 [feito] Clone raso (`--depth 1`, ex.: `~/.codex/.tmp/plugins`): `archive` falha no verify e o item nunca sai · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: erro "remote did not send all necessary objects"; o commit do enxerto ainda conta como "1 commit sem remote". Detectar `rev-parse --is-shallow-repository`: árvore limpa = sem trabalho; com trabalho = tar.gz do repo no lugar do bundle
onde: `corecleaner_lib/archive.py`, `corecleaner_lib/gitguard.py`
tag herdada: #antes-do-lancamento

### IT-016 [feito] Idade só por mtime: árvore restaurada com mtimes antigos (`cp -a`, `rsync -a`, unzip, Time Machine) parece parada há meses no minuto em que chega · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: ctime/birthtime quebram os fixtures (utime) e sobem com xattr do Spotlight, então ficou de fora (lente toctou 2026-10-22)
onde: `corecleaner_lib/plan.py` (`_build_item`), `inventory.py` (`measure`)

### IT-017 [feito] Manifesto de `undo` não é assinado (plano e inventário são) · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: registro sem `ino` pula a checagem de identidade; `_is_trash_location` aceita qualquer pasta chamada `.trash`
onde: `corecleaner_lib/trash.py` 545-700

### IT-018 [feito] Plano e inventário sem prazo de validade · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: citação (`referenced_by`), nota "keep" e processo vivo ficam congelados do dia do inventário
onde: `corecleaner_lib/plan.py` 277-296, 660-678

### IT-019 [feito] `undo` em volume externo falha fechado quando o `st_dev` renumera (replug); razão enganosa · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/trash.py` 655-660

### IT-020 [feito] "processo vivo" é só cwd: `bun run dev` parado no pai do `node_modules` não protege o `node_modules` · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/trash.py` 734-795, `inventory.py` 552-642

### IT-021 [feito] `trashed_bytes` soma tetos aparentes (clones APFS, hardlinks): nomear `apparent_bytes` e repetir a nota de ganho no resultado do `trash` · #limpeza
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/trash.py` 1085

### IT-022 [feito] Nada liga `--apply` a uma resposta humana em modo bypass; documentar ou exigir TTY/`CORECLEANER_ALLOW_APPLY` · #antes-do-lancamento
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/trash.py` 1052, `migrate.py` 656

### IT-023 [feito] stderr e `error.message` de scan/inventory/plan/ask saem sem `views.scrub` · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner.py` 186-210

### IT-024 [feito] Clone limpo e publicado com dado ignorado grande (modelos, `.wrangler/state`) é grupo 1 e o aviso "ignored large, NOT archived" do `needs_archive` se perde em `_archive_needs` · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/plan.py` 406, `trash.py` 929-947

### IT-025 [feito] Proteção "live" de D cobre só a unidade mais nova do projeto (`newest[proj]`); sessão antiga ainda aberta fica grupo 1 · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/inventory.py` 886-893

### IT-026 [feito] `brew cleanup --prune=all` também remove versões antigas instaladas, não só downloads; `npx playwright|puppeteer` resolve `./node_modules/.bin` primeiro · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/plan.py` SELF_REFILLING, `inventory.py` 1155-1192

### IT-027 [feito] "publicado" = refs remote-tracking locais, sem contato com o remoto (branch apagada no servidor ainda conta como publicada) · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/inventory.py` 476-483

### IT-028 [feito] Lixo que nenhuma categoria vê: DerivedData, simuladores, Docker, LM Studio, Gradle/Maven, Electron caches, `~/.claude/*.bak*`; entrar como `list_only` · #funcionalidade
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
detalhe: medido 2026-10-22 nesta máquina: 434 pastas, 41 GB dentro de repos, 30 GB de `node_modules` de projetos ativos; `.wrangler` 6,3 GB; `.build` 1,3 GB; `.venv`, `dist`, `.next`
onde: `corecleaner_lib/inventory.py`

### IT-029 [feito] `~/corecleaner-archive` sem cota nem expiração; `protected_cut` do arquivo vira só aviso no manifesto · #correcao
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/archive.py` 748-805, `trash.py` 1036

### IT-030 [feito] `ask --lang pt` traduz as perguntas, não os `reason`/`deny` do plano (inglês na tabela) · #limpeza
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/ask.py`, `plan.py`

### IT-031 [feito] Zero-width/variation selectors U+FE0E/FE0F passam no `sanitize_name` (canal de 1 bit por char) · #limpeza
feito: 2026-10-22
prova: registro herdado do BACKLOG.md anterior
onde: `corecleaner_lib/safety.py` 636-665
- [feito 2026-12-05] `code_sign_clone` somava 312 clones do Chrome = 578 GB num disco de 494 GB e inflava todo total do grupo 3: `bytes` agora é uma cópia, a soma fica em `evidence.apparent_upper_bound` · `corecleaner_lib/inventory.py` `_detect_J` · #correcao
- [feito 2026-12-05] Subcomando `system` (só leitura): configuração do Time Machine (destino no mesmo disco físico, espaço, histórico, intervalo, criptografia, FileVault, re-baixável no backup), snapshots `os.update`, atualização pendente, apps (só lista, `mdls` por chave, pasta de suíte, duplicado por bundle id) · `corecleaner_lib/system_audit.py` · #funcionalidade
- [adiado] "dependência viva" conta transcrição do agente (`~/.claude/projects/**/tool-results/*.txt`, `file-history`) que só CITA o caminho: 5 node_modules foram para o grupo 2 por um log de sessão; tratar citação em histórico de agente como fraca · `corecleaner_lib/inventory.py` (`_apply_refs`) · #correcao
- [adiado] `system`: nenhum teste de ponta a ponta contra `defaults export` real nem contra `diskutil` real; só runner roteirizado e uma execução manual no Mac do dono (2026-12-05) · `tests/test_system_audit.py` · #correcao
