---
name: prune-tests
description: Use to review a repository's test suite and delete what does not earn its keep, following the repo's testing rule (or rules/testing.md from ai-toolkit): unit tests that duplicate an end-to-end test, trivial getter/wrapper/serialization tests, mock-only setups, redundant table cases, end-to-end tests that repeat another. Stack-agnostic. Fans the suite out to parallel reviewer subagents over disjoint slices, then converges with build, fast suite, quality gates and the full suite. Triggers on "revise os testes e remova o que não for necessário", "poda os testes", "enxuga a suíte", "remove testes desnecessários", "prune the tests", "a suíte está grande demais".
---

# Poda da suíte de testes

**Anuncie:** "Usando a skill prune-tests para podar a suíte."

O critério de corte vem da regra de testes do repositório; [references/cut-criteria.md](references/cut-criteria.md) é o resumo operacional que os revisores aplicam. Esta skill só organiza a execução e serve para qualquer linguagem, framework ou layout.

## 1. Onde trabalhar

- Trabalhe **na branch atual**. Não crie branch nova nem worktree para a poda.
- Worktree só se for para paralelizar e mergear de volta na branch atual. Em geral não precisa: as fatias são de arquivos disjuntos e os agentes editam o mesmo checkout.
- Confira que o working tree está limpo antes de começar; o diff final tem que ser só da poda.

## 2. Descobrir a suíte

Siga [references/suite-discovery.md](references/suite-discovery.md): regra de testes, padrão dos arquivos, níveis, comandos (build, checagem estática, suíte rápida, gates, suíte completa), o que a CI roda e a pasta de suporte compartilhada. Termine com o inventário por pasta/módulo.

## 3. Fatias

- Corte em **fatias disjuntas de ~4–7k linhas**, por módulo/pasta. Arquivos que compartilham fixture, fake ou helper de teste ficam na mesma fatia.
- Suíte e2e grande vira duas ou mais fatias por grupo de arquivos.
- Pasta de suporte compartilhada (helpers, fixtures globais, setup) não entra em fatia: só você mexe nela, na convergência.
- Testes adicionados pelos commits recentes da branch são regressão recente: só saem se forem duplicação clara. Diga isso no briefing.
- Repositório pequeno (uma fatia só): faça você mesmo, sem subagent.

## 4. Despacho

Copie [assets/brief-template.md](assets/brief-template.md) para o scratchpad e preencha os placeholders com o que descobriu no passo 2. Em `{{CUT_CRITERIA_PATH}}` vai o caminho absoluto de [references/cut-criteria.md](references/cut-criteria.md). Despache **um subagent por fatia, todos na mesma mensagem**. O prompt de cada um é só: "Leia e siga o briefing em `<caminho>`. Sua fatia: `<pastas/arquivos>`" mais as suspeitas específicas da fatia (arquivos de nome parecido, arquivo muito grande, gates conhecidos).

Enquanto os relatórios chegam, dê ao usuário uma linha por relatório: quanto saiu, lacunas, decisões que são dele.

## 5. Convergência (você, não os agentes)

Na ordem, tudo verde antes de anunciar:

1. Working tree: só arquivos de teste e de suporte a teste alterados; nada staged, nada commitado.
2. Helper órfão: para cada helper da pasta de suporte que um agente apontou como possivelmente sem uso, busque referências e apague se só sobrou a definição.
3. Build/compilação e checagem estática de tudo.
4. Suíte rápida (a da CI).
5. Gates de qualidade do repo.
6. **Por último**, a suíte completa com e2e, em background. É ela que valida os cortes "coberto pelo e2e" e as asserções movidas de um teste para outro. Se a suíte completa não roda na máquina, declare o bloqueio junto da entrega.

## 6. Entrega

Relatório curto ao usuário:
- saldo (arquivos, linhas antes/depois) e tabela por fatia
- o que saiu por categoria; o que ficou de propósito (segurança, matriz de cálculo, classificação de erro, gates)
- **risco**: cortes de unidade apoiados num e2e que a CI não roda
- lacunas: feature core sem teste de fora que os agentes acharam (registrar, não compensar)
- decisões do usuário: testes desligados/pulados há tempo, duvidosos
- pergunte antes de commitar; commit separado, no formato de commit do repo

Não gere evidência visual nem doc: poda de teste não muda comportamento observável.
