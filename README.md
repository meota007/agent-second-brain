<p align="center">
  <img alt="Agent Second Brain" src="assets/hero.webp" />
</p>

<h1 align="center">Agent Second Brain</h1>

<p align="center"><b>An always-on second brain you talk to.</b><br/>
Voice note in Telegram → typed, linked knowledge in your Obsidian vault.<br/>
Runs 24/7 on a $5 VPS and the Claude subscription you already pay for — zero per-token API bills.</p>

<p align="center">
  <a href="README.ru.md">🇷🇺 Русский</a> •
  <a href="docs/setup-guide.ru.md">Полная инструкция</a> •
  <a href="docs/vps-setup.md">VPS guide</a> •
  <a href="https://github.com/smixs/autograph">autograph engine</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-blue.svg"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12+-blue.svg">
  <a href="https://github.com/smixs/agent-second-brain/stargazers"><img alt="Stars" src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fapi.github.com%2Frepos%2Fsmixs%2Fagent-second-brain&query=%24.stargazers_count&label=stars&logo=github&color=blue"></a>
  <a href="https://github.com/smixs/agent-second-brain/forks"><img alt="Forks" src="https://img.shields.io/github/forks/smixs/agent-second-brain?style=flat&logo=github"></a>
</p>

---

> [!IMPORTANT]
> **Since June 15, 2026, headless `claude -p` runs bill against a separate paid Agent SDK credit.** v3.0 sidesteps that completely: it drives one long-lived *interactive* Claude Code session — the same thing you run in a terminal, used exactly the way the subscription is meant to be used. No headless calls in the hot path (enforced by a CI guard), no per-request billing, no surprise invoice.

## Start here

| You want to… | Go to |
|---|---|
| Understand what this thing is | [Why I built this](#why-i-built-this) |
| Install it on a fresh VPS in one command | [Quick start](#quick-start) |
| Upgrade an existing v1 / v2 install | [Upgrading](#upgrading-from-v1--v2) |
| Пошаговая инструкция на русском, для новичков | [docs/setup-guide.ru.md](docs/setup-guide.ru.md) |
| Just want the memory engine for your own vault | [autograph →](https://github.com/smixs/autograph) |
| See how the persistent-session trick works | [How it works](#how-it-works) |

## Why I built this

Every productivity system dies the same way. You set it up on a Sunday, use it for two weeks, then slowly stop — because maintaining the system is more work than the work itself. Voice memos you never re-listen to. Ideas that drown in chat history. A vault of markdown files that nobody, including you, can navigate a month later.

The fix isn't another app. It's removing the organizing step entirely: **you talk, the agent files**. And it has to be *yours* — I wasn't going to pipe my private notes, clients, and goals through somebody's SaaS. Everything here runs on your own server, lands in your own Obsidian vault as plain markdown, and is small enough to actually read before you trust it with your life.

## What talking to it looks like

```
You   (voice, 40s, while walking): "Call with Alisher — they're in for the
      pilot, but want to push the start to July. I need to update the
      proposal, and remind me Friday to send the contract."

Bot:  💾 Saved: Alisher's CRM card updated (pilot, July start), linked
      to [[pilot-project]]. Reminder set: Friday 10:00 — send the contract.

      — Friday, 10:00 —

Bot:  🔔 Reminder: send Alisher the contract. Context: pilot, July start,
      proposal updated on Tuesday.
```

```
You:  what did I write about the marketing project last week?
Bot:  *finds the entries, quotes them, links the cards*
You:  turn the second idea into a project note with next steps
Bot:  *creates the note, links it to the client and this week's goals*
```

```
You:  *forwards a post, drops a photo of a whiteboard, sends a PDF*
Bot:  *reads them itself — files the takeaways into the graph, answers what it saved*
```

No commands to memorize, no categories to pick, no app to open. Telegram is the whole interface.

## Philosophy

**Voice-first.** Capture has to be cheaper than forgetting, or the system dies. A voice note costs five seconds.

**The vault is the source of truth.** Everything lives as plain markdown in *your* Obsidian vault on *your* server. Delete the agent tomorrow — you keep everything, readable forever. No lock-in, no export button needed.

**Memory that forgets, like yours.** Storage is not memory. Knowledge decays on the Ebbinghaus curve, fades through five tiers, and resurfaces when it matters — so the graph stays sharp instead of becoming a landfill.

**Interactive session, by the rules.** One persistent Claude Code session in tmux, driven the way a human drives it. No headless `claude -p` anywhere in the hot path — a CI guard fails the build if anyone tries.

**Small enough to read.** One Python process, a handful of modules, 220+ tests. You can audit the thing that reads your private notes in an evening.

## What it does

<table>
<tr><td><b>🎙 Total capture</b></td><td>Voice (Deepgram, seconds), text, photos, documents, videos, forwarded posts, whole albums — the agent reads files itself and files the takeaways. Nothing you send is ever silently dropped.</td></tr>
<tr><td><b>🧠 Knowledge graph memory</b></td><td>Powered by <a href="https://github.com/smixs/autograph">autograph</a>: typed cards, wiki-links, Ebbinghaus decay across five tiers, automatic MOC indexes, health scoring, link repair, dedup. The most thorough open-source memory layer you can drop on a vault.</td></tr>
<tr><td><b>⏰ Self-managed routines</b></td><td>"Remind me Friday at 3pm", "every weekday at 18:30 check my inbox folder" — the agent schedules its own cron jobs from plain language. One-shots, intervals, full cron expressions. No external task manager.</td></tr>
<tr><td><b>🌙 Nightly processing</b></td><td>At 21:00 your time it classifies the day's entries, writes vault cards, updates goals and long-term memory, rebuilds the graph — and sends you a daily report.</td></tr>
<tr><td><b>🔌 Claude Code, but for PKM</b></td><td>It IS Claude Code under the hood — so drop any MCP server into <code>mcp-config.json</code>, add any skill into <code>vault/.claude/skills/</code>, and your second brain grows new abilities. Like Claude Code through Telegram — for knowledge, not code.</td></tr>
<tr><td><b>🩺 Self-healing</b></td><td>A watchdog recovers a wedged session, a daily doctor sends a 🟢/🔴 canary report, broken jobs disable themselves and tell you. It just stays up.</td></tr>
</table>

## The memory engine: autograph

The part that makes this a *brain* rather than a logger is [**autograph**](https://github.com/smixs/autograph) — a typed memory layer for always-on agents, shipped here as a skill and also usable standalone on any Obsidian vault.

- **Typed graph** — every card carries a type (note, contact, project, CRM), a description for retrieval, tags, status; one `schema.json` rules them all
- **Ebbinghaus decay** — strength `1 + ln(access_count)`: each touch slows forgetting; contacts fade in ~100 days, dailies in ~25
- **Five tiers** — core → active → warm → cold → archive; touching a card promotes it back up
- **Random recall** — occasionally an archived card resurfaces next to something current. Sometimes noise. Sometimes the best idea you forgot you had.
- **Self-maintenance** — orphan detection, broken-link repair, dedup into `.trash/`, MOC generation, a 100-point health score. You never run vault chores again.

| Tier | What happens |
|------|-------------|
| **Core** | Always in context: current projects, active clients, key goals |
| **Active** | Checked regularly: recent ideas, ongoing threads |
| **Warm** | Found when you search |
| **Cold** | Surfaces only in deep searches |
| **Archive** | Almost gone — but randomly recalled for creative collisions |

## How it works

```
Telegram ──▶ bot (aiogram) ──▶ persistent Claude Code session (tmux pane)
                 │                       │
                 │                       ├──▶ Obsidian vault (plain markdown)
                 │                       └──▶ autograph: graph · decay · MOC
                 ├──▶ cron ticker ──▶ second isolated session (reminders never block chat)
                 └──▶ watchdog + daily doctor (self-healing, 🟢/🔴 report)
```

The bot never spawns `claude` per message. It keeps **one long-lived interactive Claude Code session** alive in a tmux pane and types prompts into it — which is why a 24/7 agent runs on a flat Pro/Max subscription instead of metered API tokens. Scheduled jobs fire in a second, isolated session, so a reminder going off never interrupts your conversation. A cross-process lock serializes everything; a watchdog restarts whatever wedges.

Privacy is explicit: **voice audio** goes to Deepgram for transcription, **text** goes to Anthropic through your subscription, **everything else stays on your server**. The vault never leaves the machine.

## What it costs

| Service | Cost |
|---------|------|
| Claude Pro | $20/mo |
| VPS (any cheap one) | ~$5/mo |
| Deepgram | free tier ($200 credit) |
| **Total** | **~$25/mo, flat** |

A personal assistant that organizes your life, never sleeps, and gets better the more you use it — for the price of two coffees. And because the session is interactive, the price above *stays* the price: there is no token meter to run away from you.

## Quick start

Three steps, ~15 minutes of work (full beginner walkthrough: [🇷🇺 setup-guide](docs/setup-guide.ru.md) / [🇬🇧 vps-setup](docs/vps-setup.md)).

**1. Fork this repo** (make the fork **private** — it will contain your life), then fill in `vault/goals/` and the persona in `vault/.claude/skills/dbrain-processor/references/about.md`.

**2. Get two keys**: a bot token from [@BotFather](https://t.me/BotFather), a free key from [Deepgram](https://console.deepgram.com/), plus your Telegram ID from [@userinfobot](https://t.me/userinfobot).

**3. On a fresh Ubuntu VPS:**

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/agent-second-brain/main/bootstrap.sh | bash
```

The installer interviews you for the tokens, walks you through Claude Code login (browser link), installs systemd services, and finishes with a health check. The bot messages you when it's alive. That's it — start talking.

<details>
<summary>What the installer actually does (inspect before you trust)</summary>

`bootstrap.sh` clones your fork and hands off to `setup.sh`, which only asks questions (tokens, timezone, git remote) and writes `.env` (chmod 600). All real work happens in idempotent `upgrade.sh`: uv + Python deps, tmux, Claude CLI, `dbrain-*` systemd user units, a `dbrain` CLI (`status` / `logs` / `attach` / `doctor`), permission hardening, and a first doctor run. Every script is short enough to read first.
</details>

## Upgrading from v1 / v2

One idempotent command — it migrates old units, installs what's missing, repairs permissions, and health-checks itself:

```bash
ssh your-server
cd agent-second-brain && git pull && bash upgrade.sh
```

If a migration ever goes sideways, run `claude` in the project directory and call the **migrate-doctor** skill — it diagnoses the install layout (v1/v2/v3), backs up, and repairs interactively.

## Manutenção deste fork (pt-BR)

> Esta seção é específica do fork `meota007/agent-second-brain`. O restante do README vem do upstream `smixs/agent-second-brain`.

Este repositório é uma **cópia pública** do upstream, não um fork vinculado pelo GitHub (`isFork=false`). O deploy no Easypanel usa `origin/main` + `Dockerfile`. O vault e os segredos **não** estão no repositório.

### O que é customização e não pode ser perdida

- **Motor OpenCode:** `AGENT_ENGINE=opencode`, `src/d_brain/services/opencode_session.py`, `opencode_parse.py`, a persona `deploy/brain-system-opencode.md`, as regras `deploy/opencode-workspace.md` e o switch em `runtime.py`. O caminho Claude/upstream deve continuar sendo o default quando `AGENT_ENGINE=claude`.
- **Vault custom/bind mount:** seed com `cp -an`, limpeza de `session.id` (main e cron) quando `VAULT_PATH` muda e fallback da persona para o package root quando o vault está fora da árvore do projeto (`runtime.py`).
- **STT:** `STT_PROVIDER=deepgram|elevenlabs`, `STT_LANGUAGE`, `ElevenLabsTranscriber` e a factory em `transcription.py`. O Deepgram não pode voltar a ter `language="ru"` fixo.
- **UI pt-BR + fila durável:** textos/handlers em português e `src/d_brain/services/pending.py` (fila durável para turnos de manutenção). Preservar em `bot/handlers/*`, `formatters.py`, `keyboards.py`, `chat_session.py`, `cron_runner.py`, `watchdog.py`, `processor.py` e `doctor.py`.
- **Imagem/entrypoint:** `Dockerfile` com Node + `opencode-ai`; `deploy/opencode-entrypoint.sh` com checagem do provider de STT, config do OpenCode, seed do vault e `uv run --no-sync`.
- **ENV do fork:** `AGENT_ENGINE=opencode`, `OPENCODE_MODEL`, `STT_PROVIDER`, `STT_LANGUAGE`, `DEEPGRAM_API_KEY`/`ELEVENLABS_API_KEY`, `ELEVENLABS_STT_MODEL`. As chaves ficam no Easypanel/secrets, nunca no repositório.
- **CI:** `.github/workflows/test.yml` foi removido de propósito (o token não tinha escopo `workflow`). Se for restaurar, rode `gh auth refresh -s workflow` ou use um PAT com esse escopo.
- **Testes próprios:** `tests/test_opencode_parse.py`, `tests/test_transcription.py`, `tests/test_runtime.py` (o teste do vault customizado).

### Arquivos que costumam conflitar

- `src/d_brain/services/runtime.py` — switch de engine + project root fallback.
- `src/d_brain/config.py` — campos de engine/STT.
- `src/d_brain/bot/handlers/chat.py` — factory do transcriber.
- `src/d_brain/services/transcription.py` — Deepgram com idioma configurável + ElevenLabs.
- `src/d_brain/services/doctor.py` — checagem do ENV por provider.
- `src/d_brain/bot/formatters.py`, `src/d_brain/bot/handlers/*`, `src/d_brain/bot/keyboards.py` — UI pt-BR.
- `src/d_brain/services/pending.py`, `chat_session.py`, `cron_runner.py`, `watchdog.py` — fila durável/turnos de manutenção.
- `Dockerfile`, `deploy/opencode-entrypoint.sh`, `.env.example`, esta seção do README.
- Upstream que pode afetar o fork: `processor.py`, `claude_session.py`, `tmux_parse.py`, `cron_*`, prompts fixos (alguns em russo) e testes.

### Passo a passo para atualizar

1. Garanta os remotes (uma vez):
   ```bash
   git remote -v
   git remote add upstream https://github.com/smixs/agent-second-brain.git  # só se faltar
   ```
2. Busque o upstream:
   ```bash
   git fetch upstream --prune
   git fetch --tags upstream
   ```
3. Crie uma branch de sincronização a partir da `main`:
   ```bash
   git switch main
   git pull --ff-only origin main
   git switch -c sync/upstream-$(date +%F) main   # Git Bash/Linux
   ```
4. Faça o merge (preferível a rebase, para preservar o histórico):
   ```bash
   git merge upstream/main
   # ou, para uma release estável:
   # git merge upstream/<tag>
   ```
5. Resolva os conflitos **preservando os invariantes acima**. Não aceite `--theirs`/`--ours` no automático; entenda os dois lados:
   ```bash
   git log -p upstream/main..HEAD -- <arquivo>
   git log -p upstream/main -- <arquivo>
   ```
6. Rode a validação estática (mesma do CI upstream):
   ```bash
   uv sync
   uv run ruff check .
   uv run pytest -q
   bash scripts/check-no-claude-p.sh
   ```
   Esperado: lint sem erros, suíte verde e o guard confirmando que não há `claude -p` no hot path.
7. Confira o diff contra o upstream; a superfície de customização deve continuar existindo:
   ```bash
   git diff --stat upstream/main..HEAD
   ```
8. Faça um build/smoke test da imagem e, se possível, um deploy de teste. No Easypanel, o deploy real é com **force rebuild** do serviço que usa `origin/main` + `Dockerfile`.
9. Publique:
   ```bash
   git switch main
   git merge --ff-only sync/upstream-$(date +%F)
   git push origin main
   ```
10. No Easypanel, faça o redeploy com force rebuild e confira:
    - container `running`;
    - bot fazendo polling no Telegram (HTTP 409 em `getUpdates`);
    - um `ask` de teste ou um text/voice note funcionando.

### Validação completa (repo + imagem + deploy)

Não faça o deploy se qualquer etapa falhar. Rode tudo na branch de sync antes do merge na `main`.

#### 1. Repo e histórico

```bash
git status --short
git fetch upstream --prune
git rev-list --left-right --count HEAD...upstream/main
git log --oneline upstream/main..HEAD
git diff --check
git diff --stat upstream/main..HEAD
git ls-tree --name-only HEAD .github
```

Esperado:

- `git status` vazio;
- **0 atrás** do upstream no momento do deploy (a contagem da esquerda são os commits seus);
- seus commits de customização listados;
- `git diff --check` sem erros de whitespace;
- diff restrito à superfície de customização (motor OpenCode, vault, STT, UI pt-BR, README);
- `.github` vazio (CI removido).

Confira que nenhum segredo/estado entrou no repo:

```bash
git ls-files | grep -E '(^|/)\.env$|secrets|\.token$' || echo "nenhum arquivo de segredo versionado"
```

Esperado: `nenhum arquivo de segredo versionado` (ou só placeholders documentados).

#### 2. Marcadores de customização

```bash
set -e
test -f src/d_brain/services/opencode_session.py
test -f src/d_brain/services/opencode_parse.py
test -f src/d_brain/services/pending.py
test -f deploy/brain-system-opencode.md
test -f deploy/opencode-workspace.md
grep -q "class ElevenLabsTranscriber" src/d_brain/services/transcription.py
grep -q "stt_provider" src/d_brain/config.py
grep -q "parents\[3\]" src/d_brain/services/runtime.py
grep -q "STT_PROVIDER" deploy/opencode-entrypoint.sh
grep -q "pending" src/d_brain/bot/handlers/chat.py
echo "CUSTOM_MARKERS_OK"
```

Esperado: `CUSTOM_MARKERS_OK`.

Opcional: veja se sobrou string russa na UI do bot (a palavra de parada `стоп` é intencional):

```bash
grep -rnP '[\x{0400}-\x{04FF}]' src/d_brain/bot || true
```

#### 3. Lint, testes e guard

```bash
uv sync
uv run ruff check .
uv run pytest -q
bash scripts/check-no-claude-p.sh
```

Esperado: lint limpo, suíte verde e guard ok. Se o upstream mudou dependências, atualize o lock (`uv lock`) e valide o build com `--frozen`.

#### 4. Build da imagem

```bash
docker build -t agent-second-brain:test .
docker run --rm --entrypoint sh agent-second-brain:test -c '
  set -e
  for f in src/d_brain/services/opencode_session.py src/d_brain/services/opencode_parse.py src/d_brain/services/pending.py deploy/brain-system-opencode.md deploy/opencode-workspace.md; do
    test -f "$f"
  done
  grep -q "class ElevenLabsTranscriber" src/d_brain/services/transcription.py
  grep -q "stt_provider" src/d_brain/config.py
  grep -q "parents\[3\]" src/d_brain/services/runtime.py
  grep -q "STT_PROVIDER" deploy/opencode-entrypoint.sh
  echo IMAGE_OK
'
```

Esperado: build sucesso e `IMAGE_OK`. O `Dockerfile` usa `uv sync --frozen --no-dev`; se o upstream mudou o `uv.lock`, o build falha de propósito até o lock ser integrado.

#### 5. Deploy e smoke test

1. Faça push da `main` e o **force rebuild** no Easypanel.
2. Confirme que o **commit do deploy é o mesmo SHA do push** (não um anterior).
3. Confirme deployment `done` e container `running`.
4. Confirme o polling do Telegram: `getUpdates` deve retornar **HTTP 409** (prova de que o bot está pollando). Repita 3–4 vezes; um 200 isolado pode ser corrida entre long-polls.
5. No terminal do container (ou script temporário), valide o runtime:

```bash
uv run --no-sync python -c "from d_brain.config import get_settings; s=get_settings(); print(s.agent_engine, s.stt_provider, s.stt_language, s.opencode_model)"
# esperado: opencode deepgram pt opencode-go/...

uv run --no-sync python -c "from d_brain.config import get_settings; from d_brain.services.runtime import get_session; r=get_session(get_settings()).ask('Responda apenas: ok', timeout=180); print(r.status, r.reply)"
# esperado: ok 'ok'
```

6. Teste de escrita no vault:

```bash
V=$(uv run --no-sync python -c "from d_brain.config import get_settings; print(get_settings().vault_path)")
test -w "$V"
touch "$V/projects/.write-test" && rm "$V/projects/.write-test"
test -f "$V/daily/$(date +%F).md"
echo "VAULT_OK $V"
```

7. Teste real: mande um texto e um voice note; confira a entrada no `daily/` (`[text]`/`[voice]`) e a resposta no Telegram.

#### 6. Matriz de validação

| Área | Como validar | Esperado |
| --- | --- | --- |
| Repo limpo | `git status --short` | vazio |
| Upstream | `git rev-list --left-right --count HEAD...upstream/main` | `<n> 0` antes do deploy |
| Custom files | bloco `test -f ...` acima | todos OK |
| Lint | `uv run ruff check .` | sem erros |
| Testes | `uv run pytest -q` | suíte verde |
| Guard | `bash scripts/check-no-claude-p.sh` | ok |
| CI removido | `git ls-tree HEAD .github` | vazio |
| Imagem | `docker build ...` | sucesso |
| Imagem markers | `docker run ...` | `IMAGE_OK` |
| Deploy commit | painel do Easypanel | hash = push |
| Container | painel do Easypanel | `running` |
| Polling | `getUpdates` | HTTP 409 |
| Engine/STT | settings no container | `opencode ... pt ...` |
| Ask | `ask('Responda apenas: ok')` | `ok 'ok'` |
| Vault | write test | `VAULT_OK` |

### Checklist de conclusão (repo + imagem + deploy)

- [ ] `AGENT_ENGINE=opencode` ainda sobe `OpenCodeSession` e o caminho Claude continua intacto.
- [ ] O fallback de persona para vault customizado em `runtime.py` continua.
- [ ] `STT_PROVIDER`/`STT_LANGUAGE` e a factory Deepgram/ElevenLabs continuam; sem `language="ru"` fixo.
- [ ] A UI pt-BR e a fila durável (`pending.py`, handlers, formatters, keyboards) continuam.
- [ ] `deploy/opencode-entrypoint.sh` continua checando a chave do provider selecionado.
- [ ] Lint, testes e guard passam; a imagem builda e os marcadores da imagem passam.
- [ ] Nenhum segredo, `.env`, vault ou estado (`~/.dbrain`, `~/.local/share/opencode`) entrou no diff.
- [ ] O `.github/workflows/test.yml` continua removido (ou o token foi reautorizado com `workflow`).
- [ ] O commit do deploy no Easypanel é o mesmo SHA do push.
- [ ] Deployment `done`, container `running`, bot em polling (HTTP 409).
- [ ] Settings do container: engine/STT/idioma/modelo corretos; `ask('Responda apenas: ok')` retorna `ok 'ok'`.
- [ ] Teste de escrita no vault (`VAULT_OK`) e `daily/` do dia atualizado.
- [ ] A seção "Manutenção deste fork" do README foi preservada.

### Orientações gerais

- Atualize sempre em uma branch de sync; **nunca** faça `git push --force` na `main`.
- Não use `gh repo sync`: este repositório não é um fork vinculado pelo GitHub.
- Não faça merge automático sem revisão: os conflitos no motor OpenCode, STT e UI pt-BR são esperados.
- Prefira manter o comportamento novo do upstream e reaplicar hooks pequenos; se um hook puder virar configuração, melhor.
- Isole código novo em módulos próprios (`opencode_*`, `pending.py`) e minimize edições em arquivos do upstream.
- Se o upstream mudar dependências, rode `uv lock` e valide `uv sync --frozen --no-dev` (é o que o Dockerfile usa).
- Se o upstream mudar Python/Node, ajuste o `Dockerfile` e valide o build.
- Se o upstream reintroduzir `.github/workflows`, mantenha a remoção ou reautorize `gh` com `-s workflow`; sem isso o push é recusado.
- Não commite `.env`, tokens, o vault, `~/.dbrain` ou `~/.local/share/opencode`.
- Se o conflito for no README, preserve esta seção e o restante do upstream.

### Se o upstream mexer nos mesmos arquivos

- Prefira **manter o comportamento novo do upstream** e reaplicar nossos hooks pequenos; se der, transforme o hook em configuração.
- Mantenha código novo em módulos próprios (`opencode_*`) para reduzir edições em arquivos upstream.
- Se o upstream remover/renomear algo que o fork usa (ex.: `ClaudeSession`), crie uma camada de compatibilidade; não apague o caminho OpenCode.
- Se um conflito for no README, preserve esta seção e o restante do upstream.

### Ressalvas importantes

- **Conflito conceitual:** se o upstream mudar o comportamento de um arquivo customizado de forma que não seja um merge mecânico — por exemplo, remover/renomear `ClaudeSession`, mudar o contrato da persona, mudar o seed do vault ou a assinatura do engine — **pare e peça decisão**. Não aceite `ours`/`theirs` no automático.
- **Dados:** a atualização de código não deve tocar o vault nem os volumes de estado. O vault é bind mount e não está no repo; o seed do entrypoint só roda quando `MEMORY.md` está ausente. Se um conflito mexer em `VAULT_PATH`, seed ou caminhos do vault, trate como mudança de dados e revise antes.
- **Backup:** antes de uma atualização grande, faça backup/snapshot do vault e dos volumes `brain-opencode`/`brain-dbrain`. O processo não apaga por padrão, mas uma mudança de schema/entrypoint pode.
- **Deploy:** o force rebuild usa o ENV atual; não é necessário reconfigurar chaves. Se o upstream renomear variáveis, ajuste o ENV e o `.env.example`.
- **Gate:** não faça deploy se lint, testes, guard, build, `ask` ou escrita no vault falharem. O README é o gate; se algo falhar, pare e reporte.

### Rollback

```bash
git revert <sha-do-merge>        # ou volte para o commit anterior
git push origin main
```

Depois, redeploy no Easypanel. O vault e os volumes de estado não são tocados por um rollback de código.

### Estado de referência

- Base upstream no momento em que esta seção foi escrita: `7828ed6`.
- Para ver a divergência atual (quantos commits o fork tem à frente/atrás):
  ```bash
  git rev-list --left-right --count HEAD...upstream/main
  ```

> Não use `gh repo sync`: este repositório não é um fork vinculado pelo GitHub. A atualização é feita pelo remote `upstream` acima.

## Vault structure

```
vault/
├── daily/              # Your raw daily stream (voice, text, attachments)
├── goals/              # Vision → yearly → monthly → weekly
├── business/
│   ├── crm/            # Client cards
│   └── network/        # Professional contacts
├── projects/           # Active work, leads, pipeline
├── thoughts/
│   ├── ideas/          # Ideas and brainstorms
│   ├── learnings/      # Lessons learned
│   └── reflections/    # Personal reflections
├── MOC/                # Maps of Content (auto-generated)
└── MEMORY.md           # The agent's long-term memory
```

## Skills

| Skill | What it does |
|-------|-------------|
| **dbrain-processor** | Classifies entries, writes vault cards, daily reports |
| **[autograph](https://github.com/smixs/autograph)** | The memory engine: decay, graph health, MOCs, schema-as-code, dedup |
| **cron** | The agent manages its own schedule from plain language |
| **migrate-doctor** | Diagnoses and repairs broken upgrades from older versions |

Drop your own into `vault/.claude/skills/` — the session picks them up like any Claude Code install.

## Configuration

| File | Controls |
|------|----------|
| `.env` | Tokens, timezone, model, cron tuning (see `.env.example`) |
| `vault/.claude/CLAUDE.md` | The agent's personality and rules |
| `mcp-config.json` | Optional: any MCP servers you want the brain to have |

All secrets stay in `.env` (gitignored, chmod 600). Set `CLAUDE_MODEL=sonnet` to reduce weekly-limit pressure on a 24/7 bot.

Set `TZ` to your own IANA timezone (e.g. `TZ=Europe/Moscow`) — it defaults to `UTC`, and reminders/schedules are interpreted in it. The cron skill's examples use placeholders, not a fixed zone, so the brain schedules in *your* time.

> **`dbrain restart` does not recreate the brain.** It restarts the bot process; the long-lived Claude Code tmux session deliberately survives (`KillMode=process`) — that's what keeps you on the subscription. Settings read only at session creation (`CLAUDE_MODEL`, `mcp-config.json`, the system prompt) therefore take effect only after the brain is recreated. Kill **both** sessions — the main one and the cron brain (`${brain}_cron`, where reminders run with the same settings) — and the bot rebuilds them on the next message/job:
> ```bash
> B="$(cat ~/.dbrain/brain.name)"; tmux kill-session -t "$B"; tmux kill-session -t "${B}_cron" 2>/dev/null
> ```
> Bot-level `.env` changes (tokens, `ALLOWED_USER_IDS`, `TZ`) apply on a plain restart.

## What it does NOT do

- It does **not** send your vault anywhere. Plain markdown, your disk, your git remote if you configure one.
- It does **not** use headless `claude -p` — `scripts/check-no-claude-p.sh` runs in CI and fails the build if that ever changes.
- It does **not** require any API keys beyond Telegram + Deepgram. No OpenAI, no token meter.
- It does **not** lock you in. Delete everything tomorrow; your vault still opens in Obsidian.

## Built by

[Serge Shima](https://shima.me) — 20 years in marketing (BBDO, Publicis), now running an AI creative agency in Central Asia and teaching businesses to work with AI at [aimasters.me](https://aimasters.me).

This system runs my actual life: 1,100+ vault cards, daily reports, an agent I argue with about my own calendar. It started as a weekend project and became infrastructure.

## License

[MIT](LICENSE) — do whatever you want with it.
