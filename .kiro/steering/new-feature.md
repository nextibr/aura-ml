---
inclusion: manual
---
# Como criar um módulo ou caso de uso novo
Um módulo ocupa uma pasta em `core/src/aura_core/<name>/` (domain e application) e outra em `serving/src/aura_serving/<name>/` (presentation e infrastructure). O módulo `analysis` é a referência.
## Passo a passo
1. **Confirme o escopo** em `requisitos.md` v0.4 e em `product.md`. Se estiver fora do MVP ou em "Decisões em aberto", avise antes.
2. **Nomeie** o módulo em inglês, `snake_case`, usando o glossário de `code-language.md`.
3. **Alinhe o contrato com o backend** antes de codar: rota, corpo, erros e `model_version`. A mudança nasce junto do PR do `aura-back`.
4. **Crie as pastas** (só as camadas necessárias):
   ```text
   core/src/aura_core/<name>/
   ├── domain/
   │   ├── entities.py          # entidades e value objects (dataclass frozen)
   │   ├── ports.py             # Protocols
   │   ├── rules.py             # funções puras
   │   └── errors.py
   └── application/
       ├── <verb>_<noun>_use_case.py
       └── dto.py
   serving/src/aura_serving/<name>/
   ├── infrastructure/
   │   └── <tecnologia>_<porta>.py     # ex.: onnx_sentiment_analyzer.py
   └── presentation/
       ├── routes.py
       ├── schemas.py                   # Pydantic, JSON em snake_case
       └── mappers.py
   ```
5. **Modele primeiro** (`domain/`): entidades, regras puras e erros, com testes de unidade.
6. **Defina as portas** em `ports.py` e escreva o **fake** em `core/src/aura_core/testing/`.
7. **Escreva o caso de uso**, retornando `Result`. Teste com fakes, cobrindo sucesso e cada erro de domínio.
8. **Implemente o adaptador** em `infrastructure/`. Teste contra um modelo de fixture minúsculo ou stub.
9. **Escreva a apresentação**: schema Pydantic (`extra="forbid"`, limites de tamanho), rota fina e mapper. Teste com `TestClient`.
10. **Registre no container**: ligue em `main/container.py` e inclua o router em `main/create_app.py`.
11. **Atualize as regras de arquitetura**: adicione o módulo aos contratos do `import-linter` no `pyproject.toml` e prove que barram uma violação.
12. **Atualize o contrato**: reexporte `contracts/openapi.json` e o teste de contrato.
13. **Documente**: tabela de módulos em `architecture.md`, glossário em `code-language.md`, README.
## Checklist antes do PR
- [ ] Nenhum import do interior de outro módulo.
- [ ] `domain/` e `application/` sem FastAPI, Pydantic, onnxruntime, boto3, torch nem `os.environ`.
- [ ] Rota sem regra de negócio, chamando **um** caso de uso.
- [ ] Erros previsíveis voltam como `Result`. Falha de infraestrutura lança exceção tipada.
- [ ] Resposta preserva ordem e `record_id` da entrada.
- [ ] Nenhum texto de comentário em log, erro ou métrica.
- [ ] Toda entrada validada com limites (lote, tamanho, campos extras proibidos).
- [ ] Nada carregado no import. Modelo e clientes sobem pelo container.
- [ ] JSON em `snake_case`, códigos de erro em `UPPER_SNAKE_CASE`.
- [ ] Nomes, comentários e testes em inglês.
- [ ] Sem `Any`, `print`, `pickle` ou segredo no código.
- [ ] `ruff`, `mypy`, `lint-imports` e `pytest` passam.
- [ ] Branch e commits seguem `git-workflow.md`.
