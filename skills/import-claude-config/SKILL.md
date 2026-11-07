---
name: import-claude-config
description: Use when the user gives a public GitHub repo URL - or points at this skill itself on a machine where it is not installed - and wants its config (skills, agents, hooks, rules, CLAUDE.md) set up. Lists what the repo has, downloads the repo into a directory the user informs, then installs either for the user (symlink per skill into ~/.claude/) or into the current project (copy into .claude/skills/). Remote bootstrap: fetches this SKILL.md + scripts from GitHub raw when not installed. Always asks destination first, then what to link.
disable-model-invocation: true
---

# Setup Remoto de Config do Claude a Partir do GitHub

## Visão Geral

Setup remoto de config do Claude. Num PC **sem** esta skill instalada, o usuário aponta pra URL do SKILL.md (ou do repositório) e ela se baixa sozinha — scripts inclusive — e segue o mesmo fluxo de sempre.

Em qualquer PC, o fluxo é:

1. Lista a árvore do repositório público via GitHub API (sem `git clone` só pra listar) e reporta cada arquivo como NEW, IDENTICAL, EOL-ONLY ou CONFLICT contra o destino.
2. Pergunta **em qual diretório baixar o repositório** — o usuário informa; nada vai pra um path fixo.
3. Baixa o repositório pra esse diretório (`git clone`; sem `git`, download da subárvore selecionada via API).
4. Instala no destino escolhido, perguntando antes de sobrescrever qualquer coisa.

**Destinos de instalação (o usuário escolhe um):**

1. **Para o Projeto Atual** — copia pra o `.claude/` do projeto onde você está (`skills/` → `.claude/skills/`, `agents/` → `.claude/agents/`, `CLAUDE.md` → `.claude/CLAUDE.md`, …).
2. **Para o Usuário (global)** — cria **um link por skill** (symlink) em `~/.claude/skills/<nome>` apontando pro diretório baixado; mesma regra pra agents, hooks, rules e CLAUDE.md (`~/.claude/agents`, etc.). Windows: symlink de diretório costuma exigir Developer Mode ou admin — se falhar, use junction (`New-Item -ItemType Junction`) pra diretório; pra arquivo solto (ex.: `CLAUDE.md`), copie e avise que não vai atualizar sozinho.

Os scripts usam apenas a stdlib do Python (`urllib`, sem dependência de `curl`/`bash`/`mktemp`), então rodam da mesma forma em Linux, macOS e Windows. Invoque com `python3`; se não resolver (comum no Windows), use `python`; se não houver nenhum instalado mas houver `uv`, `uv run --no-project <script.py>` baixa um Python gerenciado e roda.

O script nunca escreve dentro do diretório de instalação: só baixa/staging e reporta. Copiar ou linkar é um passo separado e deliberado, feito por você — conflitos nunca são sobrescritos silenciosamente.

**Chamaremos `<scripts>` de onde os dois `.py` estão**: `scripts/` ao lado deste SKILL.md quando a skill está instalada, ou o diretório temporário do bootstrap no modo remoto.

## Modo remoto (bootstrap)

Num PC sem a skill, aponte pra qualquer uma destas entradas:

- URL raw do SKILL.md: `https://raw.githubusercontent.com/kenzo09/ai/main/skills/import-claude-config/SKILL.md`
- URL do arquivo no GitHub: `https://github.com/kenzo09/ai/blob/main/skills/import-claude-config/SKILL.md`
- URL do repositório: `https://github.com/kenzo09/ai`

Aí:

1. **Leia o SKILL.md** e siga este guia a partir dele. Pra raw, baixe o texto com `python3 -c` + `urllib` (ou WebFetch); pra página blob, troque `/blob/` por `/raw/` ou use `raw.githubusercontent.com`.
2. **Derive `<owner>/<repo>/<ref>` e o diretório da skill a partir da URL:**
   - raw ou blob → o path depois do `<ref>` é o diretório da skill (ex.: `skills/import-claude-config`);
   - só a URL do repositório → resolva a branch default (`GET /repos/<owner>/<repo>`) e teste no raw os candidatos `skills/import-claude-config` e `.claude/skills/import-claude-config` (o que responder 200).
   Repo canônico desta skill: `kenzo09/ai`.
3. **Baixe os scripts pra um diretório temporário.** Gere um com `python3 -c "import tempfile; print(tempfile.mkdtemp())"` e rode:

   ```bash
   python3 -c "
   import urllib.request, pathlib
   base = 'https://raw.githubusercontent.com/<owner>/<repo>/<ref>/<skill_dir>/scripts'
   dest = pathlib.Path('<TEMP_DIR>')
   for f in ['list_claude_tree.py', 'fetch_claude_config.py']:
       urllib.request.urlretrieve(f'{base}/{f}', dest / f)
   print('ok', dest)
   "
   ```

4. **Continue o workflow** com `<scripts>` = `<TEMP_DIR>`. Quando a skill está instalada, os scripts estão em `scripts/` ao lado deste SKILL.md — use-os direto, sem baixar nada.

## Quando Usar

- O usuário cola/nomeia um repositório público do GitHub ("owner/repo" ou URL completa) e pede para trazer as skills, agents, hooks, rules ou CLAUDE.md dele.
- O usuário quer sincronizar/atualizar um setup `.claude/` existente a partir de um repositório que acompanha.
- **Num PC sem esta skill**, o usuário aponta pra URL dela (ou do repo) e quer o setup completo: baixar o repo num diretório que ele informa e instalar — link por skill em `~/.claude/` (global) ou cópia no `.claude/skills/` do projeto.

Não serve para: repositórios privados que exigem auth além de um `GITHUB_TOKEN` pessoal.

**Todos os repositórios são suportados:** padrão (`.claude/`), raiz (`skills/`, `rules/`, `CLAUDE.md`, etc.) e layouts híbridos (veja Layouts fora do padrão abaixo).

## Workflow

1. **Bootstrap (só se os scripts não estiverem locais).** Siga "Modo remoto (bootstrap)" acima e tenha os dois `.py` em mãos antes de seguir.

2. **Interprete a entrada.** Normalize para `owner/repo`. Remova `https://github.com/` se receber a URL completa. Pergunte ao usuário apenas se a string do repositório for genuinamente ambígua.

3. **PERGUNTE: PARA ONDE instalar?** (O usuário DEVE escolher um destes dois destinos):

   **A) Projeto Atual** — cópia pra o `.claude/` do projeto atual. `target_dir` = `.claude` (relativo, dentro do projeto; layouts fora do padrão seguem a tabela abaixo).
   **B) Usuário (global)** — um link por skill em `~/.claude/skills/` (e equivalentes: `~/.claude/agents`, `~/.claude/rules`, `~/.claude/CLAUDE.md`). `target_dir` = `~/.claude` (ou `~/.claude/<subpath>`) e o fetch leva `--external`.

   **APÓS escolher um destino, pergunte OBRIGATORIAMENTE:**

   **Q: O que será linkado?** (skills/, agents/, hooks/, rules/, CLAUDE.md, etc) após listar o que está disponível.

4. **Liste o que está disponível antes de baixar qualquer coisa:**
   ```
   python3 <scripts>/list_claude_tree.py <owner/repo> [ref] [subpath]
   ```
   - `ref`: deixe vazio (`""`) para resolver automaticamente a branch default do repositório.
   - `subpath`: default é `.claude`, que normalmente cobre CLAUDE.md, skills/, agents/, hooks/ e rules/ numa listagem só (todos ficam aninhados abaixo dele no layout padrão). Passe `"."` para listar a **raiz do repo**. Use isso quando `.claude/` vier vazio. Passe `"."` e não `"/"`: o Git Bash no Windows reescreve um `/` sozinho no path de instalação do Git.

   Isso imprime cada entrada de primeiro nível abaixo do subpath (ex.: `DIR .claude/skills/ (7 files)`) com os filhos imediatos indentados (ex.: nomes individuais de skills, arquivos de agents). Se reportar "No files found", veja Layouts fora do padrão abaixo.

5. **Sempre pergunte o que será linkado** (skills/, agents/, hooks/, rules/, CLAUDE.md, etc) após listar. Não assuma "importar tudo" por default; a listagem existe justamente para o usuário escolher. Ex.: "só as skills `foo` e `bar`, e o CLAUDE.md" vs "tudo".

6. **PERGUNTE: em qual diretório baixar o repositório?** O usuário informa o path (absoluto). Sugira `$HOME/repos/<owner>-<repo>` como default, mas quem escolhe é ele. Duas ressalvas:
   - Escolha um diretório **permanente**: no destino B os links do `~/.claude/` apontam pra ele — diretório temporário = link quebrado depois.
   - Se o diretório já for um clone do mesmo repo, será um `git pull` para atualizar (não re-clonar por cima).

7. **Baixe o repositório pro diretório informado:**
   ```
   git clone https://github.com/<owner>/<repo>.git <DIR_INFORMADO>
   ```
   (se já existir: `git -C <DIR_INFORMADO> pull`). Sem `git` disponível — ou com repo grande onde só interessa o selecionado — baixe a subárvore via API direto no diretório com `--out` (o mesmo comando já reporta status, então pule o passo 8):
   ```
   python3 <scripts>/fetch_claude_config.py <owner/repo> [ref] [root_subpath] <target_dir> --out <DIR_INFORMADO> [--external] <selected...>
   ```

8. **Reporte o status**, comparando o diretório baixado com o destino de instalação:
   ```
   python3 <scripts>/fetch_claude_config.py <owner/repo> [ref] [root_subpath] [target_dir] --from-dir <DIR_INFORMADO> [--external] <selected...>
   ```
   - `root_subpath`: mesmo valor do `subpath` do passo 4 (default `.claude`).
   - **Projeto Atual:** `target_dir` relativo dentro do projeto (`.claude`, `.claude/skills`, …). Rode o script a partir da raiz do projeto.
   - **Usuário (global):** `target_dir` = `~/.claude` (ou `~/.claude/skills`, …) e **obrigatório** `--external` (o script recusa target fora do cwd sem essa flag de propósito — só passe porque o usuário escolheu o destino global; `~` e `$HOME` são expandidos pelo próprio script).
   - `selected...`: um ou mais paths da listagem que o usuário escolheu (ex.: `.claude/skills/foo .claude/CLAUDE.md`). Omita completamente para tudo abaixo de `root_subpath`.
   - `--from-dir` não baixa nada (só compara); `--out` baixa pro diretório informado. São mutually exclusive.

   Defina `GITHUB_TOKEN` no ambiente antes se bater no rate limit não autenticado do GitHub (60 req/h).

9. **Leia o relatório.** A saída termina com linhas como:
   ```
   NEW       skills/foo/SKILL.md
   CONFLICT  agents/bar.md
   IDENTICAL rules/baz.md
   EOL-ONLY  scripts/qux.py
   SOURCE_DIR=/path/para/o/diretorio/informado
   ```
   | Status | O que fazer |
   |---|---|
   | `NEW` | Instalar. Sem perguntar: não há nada a perder. |
   | `IDENTICAL` | Nada: já é igual byte a byte. |
   | `EOL-ONLY` | Nada: mesmo conteúdo, só CRLF vs LF. Não é conflito, não pergunte, não instale. |
   | `CONFLICT` | Diferença real de conteúdo → passo 11. |

10. **Instale as entradas NEW** de `SOURCE_DIR/<root_subpath>/<path>` (na prática: do diretório informado) para `target_dir/<path>`:
    - **Projeto Atual (cópia):** use `shutil.copy` num `python -c` (**`copy`, não `copyfile`**): o `copyfile` descarta o bit de execução e um hook importado deixa de rodar no Linux/macOS. O que não serve é comando de cópia específico de shell (`cp`, `copy`, `robocopy`), que quebra a portabilidade entre SOs. Para arquivos grandes prefira a cópia via stdlib a ler+escrever, que gasta contexto sem motivo.
    - **Usuário (global) (link):** um symlink por item, com target absoluto: `ln -s <SOURCE_DIR_abs>/<path> <target_dir>/<path>` no bash, ou `New-Item -ItemType SymbolicLink -Path <target> -Target <source_abs>` no PowerShell. Se o symlink falhar (Windows sem Developer Mode/admin): junction pra diretório (`New-Item -ItemType Junction -Path <target> -Target <source_abs>`); pra arquivo solto, copie e avise que updates não propagam.
    - `IDENTICAL` e `EOL-ONLY`: nada a fazer. No destino B, se o que já existe é um arquivo/diretório **real** (não um link) e você gostaria que passasse a apontar pro clone — o que faz updates propagarem — só troque se o usuário pedir; do contrário deixe como está e comente a opção numa linha.

11. **Para todo CONFLICT, pergunte ao usuário antes de mexer.** Mostre o path e ofereça: sobrescrever com a versão remota, manter a versão local, mesclar as duas, ou ver um diff primeiro (compare `SOURCE_DIR/<root_subpath>/<path>` com `target_dir/<path>`). Nunca sobrescreva conflitos em lote sem confirmação por arquivo (ou um "sobrescreve tudo" explícito). Mostre o diff junto da pergunta quando o arquivo for pequeno: poupa uma ida e volta. No destino B, "sobrescrever" com link = **mover o existente pra `<nome>.bak-<timestamp>`** e criar o link por cima — nunca `rm -rf`.

12. **Limpeza:** delete um `SOURCE_DIR` que for temporário (staging do SO) depois que tudo for aplicado. O diretório informado no passo 6 **não** é temporário — é a fonte permanente dos links do destino B; não delete.

13. **Atualizações:** pra sincronizar depois, `git pull` no diretório informado e repita os passos 8–11.

## Layouts fora do padrão

Se o passo 4 reportar "No files found under .claude/", o repo não usa o layout padrão: em geral tem `skills/`, `rules/`, `CLAUDE.md` na raiz em vez de aninhados sob `.claude/`.

1. Rode a listagem de novo com `subpath="."` para ver a raiz do repo.
2. Mostre o que existe e pergunte o que importar (passo 5 continua valendo).
3. **Rode o fetch uma vez por subpath**, sempre mapeando pra dentro do `.claude/` do projeto (**destino A**) ou de `~/.claude/` (**destino B**, mesma tabela com `~/.claude` no lugar de `.claude`):

   | `root_subpath` (repo) | `target_dir` (destino A) | `target_dir` (destino B) |
   |---|---|---|
   | `skills` | `.claude/skills` | `~/.claude/skills` |
   | `rules` | `.claude/rules` | `~/.claude/rules` |
   | `agents` | `.claude/agents` | `~/.claude/agents` |
   | `hooks` | `.claude/hooks` | `~/.claude/hooks` |
   | `CLAUDE.md` | `.claude` | `~/.claude` |

   A regra: `target_dir` é o prefixo do destino + o mesmo nome do subpath. Exceção são arquivos soltos na raiz (`CLAUDE.md`), onde `target_dir` é só o prefixo do destino (o script já resolve o nome do arquivo).

Skills que o repo tem mas já estão instaladas e idênticas: não instale de novo, só diga que foram ignoradas.

## Depois de aplicar

Duas coisas que fazem o import parecer pronto sem estar; verifique e reporte em uma linha cada:

- **`rules/*.md` não carregam sozinhos.** Só entram em contexto se algum `CLAUDE.md` referenciar com `@rules/...`. Se importou rules, ofereça adicionar os imports.
- **`.claude/` num repo git.** Confira se está no `.gitignore`; se não estiver, avise que os arquivos vão aparecer como untracked e deixe o usuário decidir entre commitar (config do time) ou ignorar (config pessoal).

## Erros Comuns

| Erro | Por que está errado |
|---|---|
| Pular a listagem e instalar "tudo" | Tira do usuário a chance de escolher um subconjunto; sempre rode `list_claude_tree.py` e pergunte antes de baixar/instalar. |
| **Não perguntar o destino** (Projeto Atual / Usuário) antes de seguir | Cópia e link têm comportamentos e riscos diferentes; assumir um pode instalar no lugar errado. |
| **Não perguntar "o que será linkado"** após listar | O usuário pode querer só um subconjunto; importar tudo sem perguntar suja o destino. |
| **Não perguntar o diretório onde baixar o repo** | O usuário informa o diretório; `$HOME/repos/<owner>-<repo>` é só sugestão, não default silencioso. |
| Baixar pra um diretório temporário no destino Usuário | Os links em `~/.claude/` apontam pro diretório baixado; temp = link quebrado na próxima sessão. |
| Passar `target_dir` fora do cwd sem `--external` | O exit 2 é o script te avisando que o destino está errado. `--external` existe só pro destino Usuário, porque o usuário o escolheu. |
| Usar `--external` sem o usuário ter escolhido o destino global | É o destino errado. Corrija o destino, não contorne o script. |
| Sobrescrever arquivos CONFLICT automaticamente | Destrói edições locais sem volta. Sempre pergunte primeiro. |
| No destino Usuário, "sobrescrever" com `rm -rf` | Mova o existente pra `.bak-<timestamp>` antes de criar o link — link não é desculpra pra apagar conteúdo. |
| Tratar `EOL-ONLY` como conflito | Só CRLF vs LF; o conteúdo é o mesmo. Perguntar sobre isso gasta o tempo do usuário à toa. |
| Assumir que existe uma pasta `.claude/` | Alguns repositórios usam layout próprio (veja Layouts fora do padrão); confira a saída do script antes de assumir. |
| Deletar o diretório informado no passo 6 achando que é staging | Só um `SOURCE_DIR` temporário é descartável; o diretório do usuário é a fonte permanente dos links. |
