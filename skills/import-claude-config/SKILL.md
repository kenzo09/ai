---
name: import-claude-config
description: Use when the user gives a public GitHub repo URL and wants its .claude/ config (skills, agents, hooks, rules, CLAUDE.md) installed or merged. Three destinations: current project (.claude/), user global (~/.claude/), or local repo clone (symlink ~/.claude to clone/.claude/). Always asks destination first, then what to link.
disable-model-invocation: true
---

# Importando Config do Claude a Partir do GitHub

## Visão Geral

Busca a árvore do diretório `.claude/` de um repositório público do GitHub via GitHub REST API (sem `git clone`, sem baixar histórico git local) e reporta cada arquivo como NEW, IDENTICAL, EOL-ONLY ou CONFLICT comparando com o `.claude/` do projeto atual. Você então aplica as mudanças, perguntando ao usuário antes de sobrescrever qualquer coisa.

**O destino é sempre o `.claude/` do projeto em que você está**: o diretório de trabalho atual. Nunca `~/.claude/` nem qualquer config global. O `fetch_claude_config.py` recusa (exit 2) um `target_dir` que resolva fora do cwd; se o usuário quiser instalar global, ele precisa pedir isso explicitamente, e aí a cópia é feita por você fora do script.

Os scripts usam apenas a stdlib do Python (`urllib`, sem dependência de `curl`/`bash`/`mktemp`), então rodam da mesma forma em Linux, macOS e Windows. Invoque com `python3`; se não resolver (comum no Windows), use `python`.

O script nunca escreve dentro do diretório `.claude/` real: ele só baixa para um diretório temporário de staging e reporta. Copiar para o lugar definitivo é um passo separado e deliberado, para que conflitos nunca sejam sobrescritos silenciosamente.

**MODO DE IMPORTAÇÃO**

Esta skill oferece três destinos de importação. O usuário deve escolher um:

1. **Para o Projeto Atual** (`.claude/` do projeto atual) - instala skills, agents, hooks, rules, e CLAUDE.md no diretório `.claude/` do projeto onde você está.
2. **Para o Usuário (global)** (`~/.claude/` na máquina do usuário) - instala config para Claude Code em `$HOME/.claude/` (global config). Requer permissão para copiar arquivos para a máquina do usuário.
3. **Para o Repositório Local** - clona o repositório remoto para um diretório local (por padrão em `$HOME/repos/<owner>-<repo>/`), cria um symlink de `$HOME/.claude` → `<clone-dir>/.claude` (se já existir, faz `git pull` e atualiza o symlink). Instala skills, agents, hooks, rules, e CLAUDE.md dentro do clone do repositório.

Sempre pergunte ao usuário **o que será linkado** (skills/, agents/, hooks/, rules/, CLAUDE.md, etc) após listar o que está disponível.

## Quando Usar

- O usuário cola/nomeia um repositório público do GitHub ("owner/repo" ou URL completa) e pede para trazer as skills, agents, hooks, rules ou CLAUDE.md dele.
- O usuário quer sincronizar/atualizar um setup `.claude/` local existente a partir de um repositório que acompanha.
- O usuário quer usar um **configuração baseada em repositório** (clone do repositório + symlink para `~/.claude`) para skills, agents, hooks, rules, e CLAUDE.md.

Não serve para: repositórios privados que exigem auth além de um `GITHUB_TOKEN` pessoal, nem para instalar config global em `~/.claude/`.

**Todos os repositórios são suportados:** padrão (`.claude/`), raiz (`skills/`, `rules/`, `CLAUDE.md`, etc.) e layouts híbridos (veja Layouts fora do padrão abaixo).

## Workflow

1. **Interprete a entrada.** Normalize para `owner/repo`. Remova `https://github.com/` se receber a URL completa. Pergunte ao usuário apenas se a string do repositório for genuinamente ambígua.

2. **PERGUNTE: PARA ONDE importar?** (O usuário DEVE escolher um destes três destinos):

   **A) Projeto Atual** — instala skills, agents, hooks, rules, e CLAUDE.md no `.claude/` do projeto atual
   **B) Usuário (global)** — instala em `~/.claude/` (config global do usuário, copia para a máquina)
   **C) Repositório Local** — clona o repo para `$HOME/repos/<owner>-<repo>/` e faz symlink `~/.claude` → `<clone>/.claude` (se já existir, `git pull`, verifica o symlink)

   **APÓS escolher um destino, pergunte OBRIGATORIAMENTE:**
   
   **Q: O que será linkado?** (skills/, agents/, hooks/, rules/, CLAUDE.md, etc) após listar o que está disponível.

3. **Liste o que está disponível antes de baixar qualquer coisa:**
   ```
   python3 ~/.claude/skills/import-claude-config/scripts/list_claude_tree.py <owner/repo> [ref] [subpath]
   ```
   - `ref`: deixe vazio (`""`) para resolver automaticamente a branch default do repositório.
   - `subpath`: default é `.claude`, que normalmente cobre CLAUDE.md, skills/, agents/, hooks/ e rules/ numa listagem só (todos ficam aninhados abaixo dele no layout padrão). Passe `"."` para listar a **raiz do repo**. Use isso quando `.claude/` vier vazio. Passe `"."` e não `"/"`: o Git Bash no Windows reescreve um `/` sozinho no path de instalação do Git.

   Isso imprime cada entrada de primeiro nível abaixo do subpath (ex.: `DIR .claude/skills/ (7 files)`) com os filhos imediatos indentados (ex.: nomes individuais de skills, arquivos de agents). Se reportar "No files found", veja Layouts fora do padrão abaixo.

4. **Sempre pergunte o que será linkado** (skills/, agents/, hooks/, rules/, CLAUDE.md, etc) após listar. Não assuma "importar tudo" por default; a listagem existe justamente para o usuário escolher. Ex.: "só as skills `foo` e `bar`, e o CLAUDE.md" vs "tudo".

5. **Determine o `target_dir` baseado no destino escolhido no passo 2:**

   - **Projeto Atual:** `target_dir` = `.claude` (relativo, dentro do projeto atual). Rode o script a partir da raiz do projeto.
   - **Usuário (global):** `target_dir` = `$HOME/.claude` (ou `%USERPROFILE%\.claude` no Windows). Cópia manual para a máquina do usuário.
   - **Repositório Local:** clone após o passo 8. Cópia manual para `<clone-dir>/.claude`.

6. **Rode o script de fetch com os paths selecionados:**
   ```
   python3 ~/.claude/skills/import-claude-config/scripts/fetch_claude_config.py <owner/repo> [ref] [root_subpath] [target_dir] [selected...]
   ```
   - `root_subpath`: mesmo valor usado em `subpath` no passo 3 (default `.claude`).
   - `target_dir`: para Projeto Atual, sempre relativo e dentro do projeto. Para Usuário (global) ou Repositório Local, use absoluto.
   - `selected...`: um ou mais paths da listagem que o usuário escolheu (ex.: `.claude/skills/foo .claude/CLAUDE.md`). Omita completamente para importar tudo abaixo de `root_subpath`.

   Defina `GITHUB_TOKEN` no ambiente antes se bater no rate limit não autenticado do GitHub (60 req/h).

7. **Leia o relatório.** A saída termina com linhas como:
   ```
   NEW       skills/foo/SKILL.md
   CONFLICT  agents/bar.md
   IDENTICAL rules/baz.md
   EOL-ONLY  scripts/qux.py
   STAGING_DIR=/tmp/tmp.XXXXXX
   ```
   | Status | O que fazer |
   |---|---|
   | `NEW` | Copiar. Sem perguntar. |
   | `IDENTICAL` | Nada: já é igual byte a byte. |
   | `EOL-ONLY` | Nada: mesmo conteúdo, só CRLF vs LF. Não é conflito, não pergunte, não copie. |
   | `CONFLICT` | Diferença real de conteúdo → passo 9. |

8. **Copie só as entradas NEW**, de `STAGING_DIR/<root_subpath>/<path>` para `target_dir/<path>`. Não precisa perguntar: não há nada a perder. Use `shutil.copy` num `python -c` (**`copy`, não `copyfile`**): o `copyfile` descarta o bit de execução e um hook importado deixa de rodar no Linux/macOS. O que não serve é comando de cópia específico de shell (`cp`, `copy`, `robocopy`), que quebra a portabilidade entre SOs. Para arquivos grandes prefira a cópia via stdlib a ler+escrever, que gasta contexto sem motivo.

9. **Para todo CONFLICT, pergunte ao usuário antes de mexer.** Mostre o path e ofereça: sobrescrever com a versão remota, manter a versão local, mesclar as duas, ou ver um diff primeiro (compare `STAGING_DIR/<root_subpath>/<path>` com `target_dir/<path>`). Nunca sobrescreva conflitos em lote sem confirmação por arquivo (ou um "sobrescreve tudo" explícito). Mostre o diff junto da pergunta quando o arquivo for pequeno: poupa uma ida e volta.

10. **Limpeza:** delete `STAGING_DIR` depois que tudo for aplicado (é um diretório temporário do SO de qualquer forma; seguro deixar se deletar for inconveniente na plataforma atual).

11. **Se o destino for Repositório Local:** após copiar os arquivos para `<clone-dir>/.claude`, verifique:
    - Se `<clone-dir>` já existia antes: rode `git pull` no clone primeiro para atualizar, depois copie.
    - Se `<clone-dir>` não existia: `git clone https://github.com/<owner>/<repo>.git <clone-dir>` e depois copie.
    - Verifique o symlink: `ls -la ~/.claude` (ou `dir` no Windows). Se `~/.claude` já é um symlink para `<clone-dir>/.claude`, não faça nada. Se não for, crie: `ln -s <clone-dir>/.claude ~/.claude` (ou `New-Item -ItemType SymbolicLink -Path ~/.claude -Target <clone-dir>/.claude` no PowerShell).

## Layouts fora do padrão

Se o passo 2 reportar "No files found under .claude/", o repo não usa o layout padrão: em geral tem `skills/`, `rules/`, `CLAUDE.md` na raiz em vez de aninhados sob `.claude/`.

1. Rode a listagem de novo com `subpath="."` para ver a raiz do repo.
2. Mostre o que existe e pergunte o que importar (passo 3 continua valendo).
3. **Rode o fetch uma vez por subpath**, sempre mapeando para dentro do `.claude/` do projeto:

   | `root_subpath` (repo) | `target_dir` (projeto) |
   |---|---|
   | `skills` | `.claude/skills` |
   | `rules` | `.claude/rules` |
   | `agents` | `.claude/agents` |
   | `hooks` | `.claude/hooks` |
   | `CLAUDE.md` | `.claude` |

   A regra: `target_dir` é `.claude/` + o mesmo nome do subpath. Exceção são arquivos soltos na raiz (`CLAUDE.md`), onde `target_dir` é só `.claude` (o script já resolve o nome do arquivo).

Skills que o repo tem mas já estão instaladas globais e idênticas: não duplique no projeto, só diga que foram ignoradas.

## Depois de aplicar

Duas coisas que fazem o import parecer pronto sem estar; verifique e reporte em uma linha cada:

- **`rules/*.md` não carregam sozinhos.** Só entram em contexto se algum `CLAUDE.md` referenciar com `@rules/...`. Se importou rules, ofereça adicionar os imports.
- **`.claude/` num repo git.** Confira se está no `.gitignore`; se não estiver, avise que os arquivos vão aparecer como untracked e deixe o usuário decidir entre commitar (config do time) ou ignorar (config pessoal).

## Erros Comuns

| Erro | Por que está errado |
|---|---|
| Usar `git clone` em vez do script | Baixa o histórico completo e tudo mais do repositório; o script busca só a subárvore relevante via GitHub API + URLs raw dos arquivos. |
| Rodar o fetch direto, sem listar primeiro | Tira do usuário a chance de escolher um subconjunto; sempre rode `list_claude_tree.py` e pergunte antes do `fetch_claude_config.py`. |
| **Não perguntar o destino** (Projeto Atual / Usuário / Repositório Local) antes de seguir | A skill tem três destinos possíveis; assumir um sem confirmar pode importar no lugar errado. |
| **Não perguntar "o que será linkado"** após listar | O usuário pode querer só um subconjunto; importar tudo sem perguntar suja o destino. |
| Passar `target_dir` absoluto pra contornar o exit 2 | O exit 2 é o script te avisando que o destino está errado. Corrija o destino, não o contorne. |
| Sobrescrever arquivos CONFLICT automaticamente | Destrói edições locais sem volta. Sempre pergunte primeiro. |
| Tratar `EOL-ONLY` como conflito | Só CRLF vs LF; o conteúdo é o mesmo. Perguntar sobre isso gasta o tempo do usuário à toa. |
| Assumir que existe uma pasta `.claude/` | Alguns repositórios usam layout próprio (veja Layouts fora do padrão); confira a saída do script antes de assumir. |
| Esquecer de limpar o `STAGING_DIR` | Deixa diretórios temporários para trás; delete depois de aplicar as mudanças (fica no temp do SO, então deixar não é danoso, só desleixo). |
