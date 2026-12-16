---
inclusion: always
---
# Convenções de nomes
Todos os nomes são em **inglês** (ver `code-language.md`). O estilo segue o PEP 8, com os mesmos papéis de arquivo do `aura-back`.
## Arquivos, pastas e pacotes
| Item | Padrão | Exemplo |
| :--- | :--- | :--- |
| Pastas e arquivos `.py` | `snake_case` | `analysis/`, `onnx_sentiment_analyzer.py` |
| Pacotes de importação | `aura_<pacote>` | `aura_core`, `aura_serving`, `aura_training`, `aura_data_engine` |
| Arquivo com **uma classe principal** | `snake_case` do nome da classe | `analyze_comments_use_case.py` → `AnalyzeCommentsUseCase` |
| Demais arquivos | Nome do papel, no plural quando agrupam | `entities.py`, `rules.py`, `errors.py`, `ports.py` |
| Testes | `test_<arquivo>.py`, em `tests/` espelhando `src/` | `tests/analysis/application/test_analyze_comments_use_case.py` |
| Configs de treino | `kebab-case.yaml` | `bertimbau-polarity.yaml` |
| Scripts de entrada (CLI) | `snake_case`, verbo | `train.py`, `evaluate.py`, `export_onnx.py`, `publish_artifact.py` |
Sem arquivos "barrel": `__init__.py` fica **vazio** (ou só com docstring). Importe direto do arquivo.
## Código
| Item | Padrão | Exemplo |
| :--- | :--- | :--- |
| Classes, `Protocol`, enums, erros | `PascalCase`, **sem prefixo `I`** e sem sufixo `Impl` | `AnalysisBatch`, `SentimentAnalyzer` |
| Caso de uso | Verbo + objeto + `UseCase`, método `execute` | `AnalyzeCommentsUseCase` |
| Porta | Nome do papel, sem sufixo `Port` | `SentimentAnalyzer`, `NameAnonymizer`, `ArtifactStore`, `Clock` |
| Implementação de porta | Prefixo com a tecnologia | `OnnxSentimentAnalyzer`, `S3ArtifactStore`, `LocalArtifactStore`, `FakeSentimentAnalyzer` |
| Funções e variáveis | `snake_case`. Função começa com verbo | `count_valid_comments` |
| Booleanos | Prefixo `is_`, `has_`, `can_`, `should_` | `is_duplicate`, `has_evidence` |
| Constantes de módulo | `UPPER_SNAKE_CASE`, só para constantes reais | `DEFAULT_MAX_BATCH_SIZE` |
| Mapper | `to_xxx` / `from_xxx` | `to_comment`, `to_analyze_response` |
| Regra de domínio | `verb_noun`, função pura | `normalize_text`, `has_enough_evidence` |
| Tipo com garantia | `NewType` em `PascalCase` | `RecordId`, `AnonymizedText`, `ModelVersion` |
| Erros de domínio | Sufixo `Error` | `BatchTooLargeError` |
| Código de erro | `UPPER_SNAKE_CASE` | `BATCH_TOO_LARGE` |
| Schema Pydantic | `PascalCase` com sufixo `Request`, `Response` ou `Out` | `AnalyzeRequest`, `AnalyzeResponse` |
| Variáveis de ambiente | `ML_` + `UPPER_SNAKE_CASE` | `ML_MAX_BATCH_SIZE`, `ML_MODEL_VERSION`, `S3_BUCKET_ML` |
## API
O JSON da API é `snake_case`, igual ao código Python. Não há conversão de caixa, só mapeamento entre schema Pydantic e DTO de `application` nos `mappers.py` de `presentation`.
## Arquivos fixos por camada
- `domain/`: `entities.py`, `ports.py` (portas), `rules.py` (funções puras), `errors.py`.
- `application/`: um `<verb>_<noun>_use_case.py` por caso de uso e `dto.py` para entradas e saídas.
- `infrastructure/`: `<tecnologia>_<porta>.py` (ex.: `onnx_sentiment_analyzer.py`).
- `presentation/`: `routes.py`, `schemas.py`, `mappers.py`.
## Regras
- Nomes revelam intenção. Evitar `data`, `info`, `item`, `temp`, `handle`, `manager`, `helper`, `utils`, `common` soltos.
- Sem abreviações obscuras. Permitidas: `id`, `url`, `dto`, `api`, `ml`, `nlp`, `ner`, `pii`, `onnx`, `s3`.
- Imports **absolutos** a partir do pacote (`from aura_core.analysis.domain.entities import ...`). Sem `from x import *` e sem import relativo entre camadas.
- A pasta do módulo tem o mesmo nome em `core`, `serving` e na documentação (`analysis`, `anonymization`).
- Um conceito, um nome. Consulte o glossário em `code-language.md`.
