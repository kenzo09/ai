# Descoberta da suíte

A skill não assume stack. Antes de fatiar, levante no próprio repositório:

| O quê | Onde procurar |
|---|---|
| Regra de testes | `.claude/rules/testing.md`, `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING*`; sem nenhuma, `rules/testing.md` do ai-toolkit |
| Padrão dos arquivos de teste | nomes como `*_test.*`, `*.test.*`, `*.spec.*`, `test_*.*`, `*Test.*`, `*Tests.*`; pastas `tests/`, `test/`, `__tests__/`, `spec/`, `e2e/` |
| Níveis (e2e, integração, unidade) | README ou doc de testes, nome das pastas, config do runner (projetos/perfis separados), tags/categorias nos testes |
| Comandos | scripts de build (`Makefile`, `package.json`, `justfile`, `Taskfile`, `build.gradle`, `pom.xml`, `*.csproj`, `pyproject.toml`, `Cargo.toml`…) e o README |
| O que a CI roda | config da pipeline (`Jenkinsfile`, `.gitlab-ci.yml`, `.github/workflows/`, `azure-pipelines.yml`…) |
| Pasta de suporte compartilhada | helpers, fixtures globais, setup do runner usados por várias pastas de teste |

Separe os comandos em:

- **build/compilação** e **checagem estática** (type check, vet, analyzer)
- **suíte rápida**: a que a CI roda, sem infra externa
- **gates de qualidade**: lint, arquitetura, convenção de nome
- **suíte completa**: com e2e e a infra que ele exige (banco, containers, serviços locais)

**Anote se o e2e roda na CI.** Se não roda, todo corte de unidade apoiado num e2e tira cobertura da pipeline; isso vai no relatório como risco.

Inventário: liste os arquivos de teste versionados (`git ls-files` com o padrão descoberto) com contagem de linhas, agrupados por pasta/módulo. É a base das fatias.
