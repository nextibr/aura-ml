---
inclusion: always
---
# Arquitetura do ML (arquitetura limpa, por módulo e por camada)
Stack: Python 3.12, `uv` (workspace), FastAPI + Uvicorn, ONNX Runtime (serving), PyTorch + Transformers (**só** em `training/`), `ruff`, `mypy --strict`, `pytest`, `import-linter`.
A organização espelha o `aura-back`: **primeiro por módulo de negócio, depois por camada**. As regras são verificadas por `import-linter` no CI (`uv run lint-imports`) e quebram o build se violadas.
## Camadas e regra de dependência
```text
presentation  ->  application  ->  domain  <-  infrastructure
                  main/ (composition root) liga tudo
```
| Camada | Onde | Responsabilidade | Pode importar |
| :--- | :--- | :--- | :--- |
| Domain | `core/.../<module>/domain/` | Entidades, value objects, **portas** (`Protocol`), regras puras, erros de domínio | `domain/` do mesmo módulo, `shared/kernel` |
| Application | `core/.../<module>/application/` | Casos de uso (um por arquivo). Orquestram domínio e portas | `domain/` e `application/` do mesmo módulo, `shared/kernel` |
| Infrastructure | `serving/.../<module>/infrastructure/` | Implementa as portas: ONNX Runtime, NER, S3, disco | `core` (domain e portas), `shared/infrastructure` |
| Presentation | `serving/.../<module>/presentation/` | Rotas FastAPI e schemas Pydantic. **Finos**: validam, chamam **um** caso de uso, traduzem o resultado | `core` (application e domain), `shared/presentation` |
| Main | `serving/.../main/` | Composition root: DI manual, `create_app`, config validada | Tudo |
`core` e `serving` são **pacotes separados** do workspace. `core` nunca importa `serving`.
## Estrutura de pastas
```text
aura-ml/
├── pyproject.toml                    # workspace uv, ruff, mypy, import-linter
├── contracts/                        # contratos compartilhados com o aura-back (corpus de anonimização, OpenAPI)
├── core/                             # Python puro. SEM torch, fastapi, pydantic, onnxruntime, boto3
│   ├── src/aura_core/
│   │   ├── shared/kernel/            # Result, DomainError, Clock, tipos NewType
│   │   ├── analysis/{domain,application}/
│   │   ├── anonymization/{domain,application}/
│   │   └── testing/                  # fakes das portas (nunca importado por código de produção)
│   └── tests/
├── serving/                          # API interna. Roda na EC2 ARM64, sem torch
│   ├── Dockerfile
│   ├── src/aura_serving/
│   │   ├── main/                     # config.py, container.py, create_app.py
│   │   ├── shared/{presentation,infrastructure}/   # error handler, correlation id, ArtifactStore (S3/local)
│   │   ├── analysis/{presentation,infrastructure}/
│   │   └── anonymization/{presentation,infrastructure}/
│   └── tests/
├── training/                         # CLI on-premise na GPU RTX. Tem torch. Depende de core
│   ├── configs/                      # hiperparâmetros versionados (YAML)
│   └── src/aura_training/
├── data-engine/                      # Coleta (Apify, Retenção Zero), anonimização, validação de schema (A20)
│   ├── schemas/                      # interaction_schema.json
│   └── src/aura_data_engine/
└── .github/workflows/                # ci.yml, deploy-hml.yml, deploy-prd.yml
```
`training/` e `data-engine/` entram no workspace (`[tool.uv.workspace].members`) quando ganharem o primeiro código. Cada um segue as mesmas camadas.
## Módulos do MVP
| Módulo | Responsabilidade | Requisitos |
| :--- | :--- | :--- |
| `analysis` | Polaridade, confiança e embedding opcional de um lote de comentários | `RF-013` |
| `anonymization` | Etapa 2 da anonimização: remoção de nomes de pessoas (NER) | `RF-011` |
Módulo novo só nasce depois de decidir o escopo em `product.md` ("Decisões em aberto"). Passo a passo em `new-feature.md`.
## Regras obrigatórias
1. `domain/` e `application/` **não** importam FastAPI, Pydantic, onnxruntime, boto3, torch, transformers, numpy, `os.environ`, `open`, `requests`. É Python puro e testável sem infraestrutura.
2. Casos de uso dependem de **portas** (`Protocol`), nunca de adaptadores. Dependências chegam pelo construtor, montadas em `main/container.py`.
3. Rotas **não** têm regra de negócio. Validam a entrada com Pydantic, chamam **um** caso de uso e traduzem o `Result`.
4. Um módulo **não** importa o interior de outro, em nenhuma camada. Compartilhado vai para `shared/`.
5. Casos de uso são classes com um método `execute(input)`, retornando `Result[Output, DomainError]`.
6. Erros previsíveis (lote grande, `record_id` repetido, texto vazio) são **valor** (`Result`). Falha de infraestrutura (modelo ausente, S3 fora) lança exceção tipada.
7. Pydantic só na borda: schemas HTTP e `Settings`. No domínio, use `dataclass(frozen=True, slots=True)`.
8. `os.environ` só em `main/config.py`. O resto recebe a configuração por parâmetro.
9. **Sem efeito colateral no import.** Modelo ONNX, tokenizer e cliente S3 carregam no startup, via container, nunca no topo do módulo.
10. Sem estado global mutável e sem singleton manual. O container guarda as instâncias.
11. Sem herança de implementação. Herança só para hierarquia de erros.
12. Sem `pickle`, `joblib`, `torch.load` nem `eval` sobre dado externo. Artefatos são ONNX e `safetensors`.
## Treino e serving compartilham o `core`
Treino e inferência precisam aplicar **exatamente** o mesmo pré-processamento e o mesmo mapa de rótulos. Por isso:
- Normalização de texto, ordem e nome dos rótulos ficam no `core` (`analysis/domain`), usados pelos dois.
- O tokenizer vai **dentro do artefato** (`tokenizer.json`), gerado no treino e carregado no serving. Nunca baixar tokenizer da internet em produção.
- Existe um teste de paridade: mesmos textos pelo modelo PyTorch e pelo ONNX devolvem scores próximos (ver `testing.md`).
## Contrato HTTP interno (`http://ml:8000`)
A API **não** passa pelo Caddy. Só o container `api` do `aura-back` a chama (`ML_API_URL`). O backend valida a resposta com Zod e tem timeout e retry.
| Rota | Descrição |
| :--- | :--- |
| `GET /health` | `{ "status": "ok", "model_version": "..." }` |
| `POST /v1/analyze` | Recebe comentários **já anonimizados** (`record_id`, `text`). Devolve por comentário: `polarity`, `confidence`, `scores` e, se pedido, `embedding`. Sempre com `model_version` |
| `POST /v1/anonymize` | Recebe textos já mascarados pela etapa 1 (Node). Devolve o texto sem nomes. O texto nunca é logado |
Regras do contrato:
- JSON em `snake_case`. Resposta preserva ordem e `record_id` da entrada.
- Erro: `{ "error": { "code": "BATCH_TOO_LARGE", "message": "...", "correlation_id": "..." } }`. `code` em `UPPER_SNAKE_CASE`, estável.
- `X-Correlation-Id` aceito se casar com `[A-Za-z0-9._-]{1,64}`, senão é gerado. Sempre devolvido.
- Status: `413` lote acima de `ML_MAX_BATCH_SIZE`, `422` entrada inválida, `503` modelo indisponível, `500` falha inesperada.
- O OpenAPI gerado pelo FastAPI é exportado para `contracts/openapi.json` e conferido em teste de contrato. Mudou o contrato, mude os dois repositórios no mesmo ciclo.
## Ambiente de execução
- `serving/` roda em container ARM64 (`ml:8000`) na EC2 `t4g`, **sem torch e sem CUDA**, usuário não root. Memória limitada: um único processo, uma sessão ONNX compartilhada.
- Endpoints de inferência são `def` (threadpool), não `async def`, porque a inferência é CPU. Nada de trabalho bloqueante dentro de `async def`.
- `training/` roda só no servidor on-premise (RTX). Nunca na EC2 nem no CI.
- Artefatos vivem em `s3://{env}-aura-ml/{env}/aura/ml/<model>/<version>/` (ver `ml-lifecycle.md`). O serving escolhe a versão por `ML_MODEL_VERSION`.
