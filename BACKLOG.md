# BACKLOG

<!-- backlog: semente -->
<!-- Seed level: the Vibeguide card grammar with no gateway scripts. Upgrade to `solo` through the method's ADOPT.md; no card needs rewriting. -->

**RESULTADO ATIVO:** Agora você consegue: achar o espaço em disco que agentes de código deixam para trás e limpar só o que você aprovar, com tudo indo para a Lixeira.

**ESTADO:** parado · 9 cards da auditoria do mestre 2026-12-06 registrados (IT-032 a IT-040, todos backlog, nenhum corrigido) · próximo: promover IT-032 e IT-033 (severidade alta) a `pronto`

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

### IT-032 [backlog] Migrate: não publicar segredo nem pular hook no push das tags · #correcao
severidade: alta
Objetivo: `migrate --apply` segura a branch cujo diff traz nome protegido (.env, *.pem, *.key) e não usa `--no-verify`.
evidência: `skills/corecleaner/scripts/corecleaner_lib/migrate.py:462-464, 568` (push `--no-verify` das tags `arquivo-<date>/<branch>` roda antes da cópia, linha 578; sem checar remoto público nem nomes protegidos; guardas atuais em 434-451)
correção mínima: tirar `--no-verify`; antes de cada push listar `git diff --name-only <merge-base>..<sha>` e segurar a branch se algum caminho casar com `safety.protected_component`
Verify:
- [ ] V1 `rg -n "no-verify" skills/corecleaner/scripts/corecleaner_lib/migrate.py` retorna 0 linhas
- [ ] V2 `python3 -m unittest tests.test_migrate -v` passa com um teste novo "branch with .env is held"
Origem: auditoria do mestre 2026-12-06 (corecleaner--risco.md)

### IT-033 [backlog] Windows: `--apply` e checagem de processo vivo não podem falhar aberto · #antes-do-lancamento
severidade: alta (risco: alta no item 1; saúde: alta)
Objetivo: no Windows, `trash --apply` e `migrate --apply` saem com exit 2 a menos que `CORECLEANER_WINDOWS_BETA=1`, e `_live_reason` responde "cannot verify running processes; treated as live" em vez de None.
evidência: `skills/corecleaner/scripts/corecleaner_lib/trash.py:949-950` (retorna None no Windows; só o teste de mtime de 1 h protege; em macOS/Linux falha fechado em 960-961); `skills/corecleaner/scripts/corecleaner.py:151-153` e `corecleaner_lib/common.py:109` (só aviso, sem recusa); ver IT-009 (job Windows nunca rodou, `gh run list -e workflow_dispatch` = 0)
correção mínima: recusa em `common.apply_guard` sem o opt-in; `_live_reason` falha fechado no Windows
Verify:
- [ ] V1 `python3 -m unittest discover -s tests -t . -k windows_beta` exit 0 e pelo menos 1 teste rodou
- [ ] V2 `python3 -m unittest tests.test_trash -v` passa com um teste novo que faz patch de `os_kind` para `windows` e espera motivo não None
Origem: auditoria do mestre 2026-12-06 (corecleaner--risco.md, corecleaner--saude.md)

### IT-034 [backlog] `--apply` fora de terminal recusa por padrão · #correcao
severidade: média
Objetivo: `trash --apply` e `migrate --apply` sem TTY saem com exit 2, a não ser que `CORECLEANER_ALLOW_APPLY=1` esteja setado.
evidência: `skills/corecleaner/scripts/corecleaner_lib/common.py:113-119` (hoje só aviso; recusa exige `CORECLEANER_REQUIRE_TTY_APPLY=1`); só uma regra de prompt segura (`skills/corecleaner/SKILL.md:25`); continua IT-022
Verify:
- [ ] V1 `python3 skills/corecleaner/scripts/corecleaner.py trash --plan X --ids c000000 --apply </dev/null | cat` sai com exit 2
Origem: auditoria do mestre 2026-12-06 (corecleaner--risco.md)

### IT-035 [backlog] `git stash list` que falha não pode virar "0 stashes" · #correcao
severidade: média
Objetivo: rc != 0 em `git stash list` marca o repo como em risco (grupo 2, `archive_then_trash`) e registra "unverified".
evidência: `skills/corecleaner/scripts/corecleaner_lib/inventory.py:598` (contradiz o docstring "Fails closed" em :563); `corecleaner_lib/plan.py:477-486`; `archive.py:357-359` recontagem na hora de mover limita o efeito a oferta errada
correção mínima: `else 1` mais `ctx.note_unverified("git stash")` quando rc != 0
Verify:
- [ ] V1 `python3 -m unittest discover -s tests -t . -k stash_failure` exit 0 e pelo menos 1 teste rodou
Origem: auditoria do mestre 2026-12-06 (corecleaner--saude.md)

### IT-036 [backlog] Instalação por tag de release, não pela ponta da main · #correcao
severidade: média
Objetivo: o README instala `--branch vX.Y.Z` e cada release só sai com o CI verde.
evidência: `README.md:28, 33` (`git clone` e `npx skills add` sem tag); `.github/workflows/ci.yml:7-9` (CI só roda depois do push na `main`); proteção de branch não verificada
Verify:
- [ ] V1 `rg -n "git clone|npx skills add" README.md` mostra uma tag em cada linha de instalação
Origem: auditoria do mestre 2026-12-06 (corecleaner--risco.md)

### IT-037 [backlog] Plano de migrate com validade · #correcao
severidade: baixa
Objetivo: `migrate --apply` com um plano mais velho que `MAX_AGE_HOURS` sai com exit 42, como o `trash`.
evidência: `skills/corecleaner/scripts/corecleaner_lib/migrate.py:267-297, 658-675` (sem validade); `corecleaner_lib/trash.py:1293-1295` (trash expira em 12 h)
correção mínima: chamar `plan_mod.stale_reason("plan", plan["created"])` em `_run_migrate` quando `apply`
Verify:
- [ ] V1 `rg -n "stale_reason" skills/corecleaner/scripts/corecleaner_lib/migrate.py` retorna pelo menos 1 linha
- [ ] V2 `python3 -m unittest tests.test_migrate -v` passa
Origem: auditoria do mestre 2026-12-06 (corecleaner--risco.md)

### IT-038 [backlog] REFERENCE.md não pode dizer que Windows roda no CI · #limpeza
severidade: média
Objetivo: `docs/REFERENCE.md:55` descreve o job Windows como manual e nunca rodado (ou cita o run que rodou).
evidência: `docs/REFERENCE.md:55` ("and in CI") contra `.github/workflows/ci.yml:39` (`if: github.event_name == 'workflow_dispatch'`); 0 runs; relacionado a IT-009
Verify:
- [ ] V1 `rg -c "and in CI" docs/REFERENCE.md` não imprime nada (exit 1)
Origem: auditoria do mestre 2026-12-06 (corecleaner--saude.md)

### IT-039 [backlog] Atualizar a linha ESTADO do BACKLOG · #limpeza
severidade: baixa
Objetivo: ESTADO cita o último commit real e o que vem a seguir.
evidência: `BACKLOG.md:8` dizia "último commit em 2026-10-22" com 5 commits depois (6c8cd9f..05e9691, 2026-12-05)
Verify:
- [ ] V1 `rg -o "último commit em [0-9-]{10}" BACKLOG.md` é igual a `git log -1 --format=%ad --date=short`
Origem: auditoria do mestre 2026-12-06 (corecleaner--saude.md)

### IT-040 [backlog] Cards feito com prova citável e itens sem id dentro da Fila · #limpeza
severidade: baixa
Objetivo: todo `feito` tem SHA ou comando+exit; as 4 linhas sem id ganham IT-NNN e as 2 adiadas vão para a Fila.
evidência: `BACKLOG.md:16` (regra) contra 27 cards com `prova: registro herdado` (ex.: `BACKLOG.md:47`); linhas sem id no fim do arquivo (2 `[feito 2026-12-05]`, 2 `[adiado]`)
Verify:
- [ ] V1 `rg -c "prova: registro herdado|^- \[(feito|adiado)" BACKLOG.md` não imprime nada (exit 1)
Origem: auditoria do mestre 2026-12-06 (corecleaner--saude.md)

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
