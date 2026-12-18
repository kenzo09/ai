# Briefing: poda de testes

Repositório: {{REPO_PATH}} (branch {{BRANCH}}, checkout principal; outros agentes editam outros arquivos ao mesmo tempo). Trabalhe SÓ aí, sem criar branch nem worktree. NUNCA commite; não rode comandos git que mudem index, branch ou stash (stash, checkout, reset, rm --cached). Responda em {{LANGUAGE}}.

## Critério

Leia, nesta ordem: {{TESTING_RULE_PATH}}, {{TEST_DOCS_PATH}} e {{CUT_CRITERIA_PATH}}. O último diz o que remover, o que manter e o que está fora do escopo.

Neste repo, e2e são: {{E2E_LOCATION}}. A CI roda: {{CI_SUITE}}.

Fixture/dado de teste/helper que ficar órfão dentro da sua fatia: apague. Helper da pasta de suporte compartilhada ({{SUPPORT_PATH}}): não toque, só reporte se ficou sem uso.

## Verificação (obrigatória antes de responder)

- checagem estática da sua fatia: {{STATIC_CHECK_CMD}}
- testes rápidos da sua fatia: {{FAST_TEST_CMD}}
- fatia de e2e: só compile/cheque; NÃO rode a suíte e2e (infra compartilhada). Se a checagem quebrar por arquivo fora da sua fatia, espere 1 min e rode de novo; se for helper que você removeu e outro arquivo usa, restaure.
- arquivo fora da sua fatia: não toque.

## Relatório (curto, é tudo que volta)

1. Removidos: `arquivo[:teste]`, linhas aproximadas, motivo em uma linha (e o e2e que cobre, quando duplicação)
2. Duvidosos mantidos: uma linha cada
3. Feature core sem teste de fora que você notou (lacuna, não compense)
4. Resultado da verificação
