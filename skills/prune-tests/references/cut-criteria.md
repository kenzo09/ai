# Critério de corte

Vale a regra de testes do repositório; isto é o resumo operacional que os revisores aplicam. Todo teste precisa responder: **o que o usuário perde se isso quebrar?**

Ordem de preferência: e2e (fala com o sistema pela borda: UI, API, CLI) > integração > unidade. Unidade só fica quando a lógica é crítica **e** o caso não dá para provocar de fora.

## Remover (arquivo, teste ou linha de tabela)

- getter, wrapper que só delega, enum, helper trivial, serialização que só confere anotação ou campo omitido
- teste cujo setup é majoritariamente mock/fake/stub: testa o mock
- caso de unidade que duplica comportamento já coberto por e2e (buscar no e2e antes e citar o teste que cobre)
- detalhe de implementação (ordem interna, identidade de objeto ou cache, texto interno) sem efeito observável
- duplicação: casos redundantes numa tabela, dois testes provando a mesma coisa
- no e2e: teste que prova o mesmo que outro e2e; checagem trivial (um 404 isolado) sem valor para o usuário
- arquivo pequeno que repete o setup de um journey maior: mover a asserção útil para dentro do journey, só se isso encolher o código

## Manter

- a única cobertura de fora de uma feature core
- fronteira de segurança: authz, isolamento de tenant, SSRF, redaction, path traversal
- matriz grande de cálculo
- classificação de erro que decide retry ou perda de dado
- regressão de bug real que a borda não reproduz (nome ou comentário citando bug/incidente)
- gates de pipeline: checagem de arquitetura, migrations, validação de arquivos de config/catálogo
- testes adicionados pelos commits recentes da branch, salvo duplicação clara

**Na dúvida, mantenha e liste como duvidoso.** Remover cobertura real é pior que deixar um teste a mais.

## Fora do escopo da poda

- escrever teste novo para compensar lacuna (lacuna se registra, não se compensa)
- mexer em código de produção
- reescrever teste que fica (só remover import/helper que ficou sem uso)
