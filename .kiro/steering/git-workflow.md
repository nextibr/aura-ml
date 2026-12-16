---
inclusion: always
---
# Fluxo de Git
Commits, branches e PRs são escritos em **inglês**. As regras são as mesmas do `aura-back` e do `aura-front`.
## Branches permanentes
| Branch | Efeito |
| :--- | :--- |
| `develop` | Integração. Recebe os PRs de trabalho. **Sem deploy** |
| `hml` | Push/merge dispara deploy automático em HML (`us-east-1`) |
| `main` | Push/merge dispara deploy automático em PRD (`sa-east-1`), com trava de confirmação |
Promoção: `develop` → `hml` → `main`, sempre por Pull Request.
**Nunca** fazer push direto em `develop`, `hml` ou `main`. Todo trabalho entra por Pull Request. O deploy só roda quando `serving/` ou `core/` mudam e o app existe.
## Nome de branch
Formato: `<type>/<short-description>`, em `kebab-case`, em inglês. Criada a partir de `develop`, com PR de volta para `develop`.
Tipos: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`, `perf`.
```text
feat/analysis-onnx-sentiment-analyzer
fix/serving-correlation-id-validation
refactor/core-extract-text-normalization
chore/training-bertimbau-config
```
## Mensagem de commit
Formato: `<type>: <description>` (Conventional Commits **sem escopo**, ou seja, **sem parênteses**).
- `type` em minúsculas, seguido de `:` e um espaço.
- Descrição em inglês, no **imperativo**, minúscula, sem ponto final.
- Primeira linha com no máximo 72 caracteres.
- Corpo opcional, separado por linha em branco, explicando o **porquê**.
- Um commit, uma mudança lógica.
| Tipo | Uso |
| :--- | :--- |
| `feat` | Funcionalidade nova |
| `fix` | Correção de bug |
| `refactor` | Mudança de código sem alterar comportamento |
| `test` | Criação ou ajuste de testes |
| `docs` | Documentação e steering |
| `chore` | Manutenção, dependências, configs de treino |
| `ci` | Pipelines e workflows |
| `perf` | Melhoria de desempenho |
Certo:
```text
feat: add onnx sentiment analyzer adapter
fix: reject unsafe correlation ids
refactor: extract polarity scores validation
```
Errado:
```text
feat(analysis): add analyzer            # sem parênteses
Added the analyzer.                     # sem tipo, passado, ponto final
feat: Adiciona analisador de sentimento # deve ser em inglês
```
## Verificação automática
- **Hoje:** o CI (`ci.yml`) roda `ruff`, `mypy`, `lint-imports` e `pytest` em todo PR.
- **Pendente:** hooks locais (`pre-commit`) e checagem de formato de commit e de nome de branch, equivalentes ao Husky + commitlint do backend. Até existirem, siga as regras acima à mão. Não contorne checagens com `--no-verify`.
## Pull Request
- Título no mesmo formato do commit: `<type>: <description>`.
- Descrição em inglês: o que mudou, por quê e como testar. Mudança de contrato HTTP cita o PR correspondente no `aura-back`.
- PR pequeno e focado. O CI precisa estar verde.
- Sem `.env`, segredos, dados de comentários, datasets ou modelos (`.onnx`, `.pt`, `.safetensors`) no commit.
- Mudança de taxonomia, dimensão do embedding ou do contrato vai em PR próprio, ou claramente separada.
