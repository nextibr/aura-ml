---
inclusion: fileMatch
fileMatchPattern: "**/tests/**/*.py"
---
# Estratégia de testes
## Pirâmide
| Nível | Ferramenta | O que cobre |
| :--- | :--- | :--- |
| Unidade | `pytest` | `domain/rules.py`, value objects, normalização de texto, mappers |
| Caso de uso | `pytest` + fakes das portas | Orquestração, `Ok` e cada `Err`, sem modelo real |
| Adaptador | `pytest` + `onnxruntime` real | `OnnxSentimentAnalyzer` contra um **modelo ONNX minúsculo** de fixture. `S3ArtifactStore` contra stub local (`moto` ou disco) |
| HTTP | `pytest` + `fastapi.testclient` | Rotas, validação, error handler, `correlation_id`, limites |
| Contrato | `pytest` | `/v1/analyze` e `/v1/anonymize` contra `contracts/openapi.json`. Corpus de anonimização |
| Paridade treino/serving | `pytest` (marcado `gpu_free`) | Mesmos textos no modelo PyTorch e no ONNX: scores próximos dentro de tolerância |
| Qualidade do modelo | `training/evaluate` | `F1 ≥ 0,75` e acurácia `≥ 80%` no `test_set` (`RNF-011`). **Gate de release**, não roda a cada push |
| Desempenho | Benchmark em `t4g` (ARM) | Latência p95 e memória do ONNX FP16/INT8. Calibra o limite de lote |
Cobertura alta em `domain/` e `application/`. Sem meta numérica rígida para `presentation/`.
## Regras
- Testes ficam em `tests/` de cada pacote, **espelhando** `src/` (`core/tests/analysis/application/test_analyze_comments_use_case.py`). Ficam fora de `src/` para não irem na imagem de produção.
- Fakes das portas ficam em `core/src/aura_core/testing/` (`FakeSentimentAnalyzer`, `FakeNameAnonymizer`, `FakeArtifactStore`, `FixedClock`). Código de produção **nunca** importa de `aura_core.testing` (o `import-linter` verifica).
- Nome do teste descreve o comportamento em inglês: `test_returns_batch_too_large_error_when_comments_exceed_limit`.
- Estrutura **Arrange / Act / Assert**, um comportamento por teste. Use `pytest.mark.parametrize` para variações da mesma regra.
- Testar **comportamento**, não implementação. Sem verificar chamadas internas quando o resultado já prova o efeito.
- Casos de uso são testados com **fakes**, não com `mock.patch` de módulo.
- Fakes implementam a mesma porta que a versão real (Liskov) e devolvem os mesmos tipos e erros.
- Relógio por `Clock` falso. Nunca `datetime.now()` direto no código testado.
- Testes são determinísticos: seed fixa, sem rede externa, sem depender de ordem.
- Dados de teste **não** contêm comentários reais nem dados pessoais. Use texto sintético.
- Modelos de fixture ficam pequenos (KB) e são gerados por script versionado. Nunca commitar `.onnx` grande (`.gitignore` já bloqueia `*.onnx`).
- Bug corrigido ganha teste de regressão.
## Testes obrigatórios (arquitetura)
1. **Fronteiras de camada:** `uv run lint-imports` roda no CI. Ao mudar um contrato, prove que ele barra uma violação criada de propósito.
2. **Ordem e rastreabilidade:** a resposta mantém a ordem e todos os `record_id` da entrada, sem perder nem duplicar itens.
3. **Lote acima do limite:** responde `413 BATCH_TOO_LARGE`, sem rodar o modelo.
4. **Modelo ausente:** responde `503 MODEL_UNAVAILABLE` com `correlation_id`. `/health` não derruba o processo.
5. **Scores válidos:** cada `scores` soma 1 (tolerância) e `confidence` é o maior valor.
6. **Anonimização:** o serviço passa pelo **corpus compartilhado** (`contracts/anonymization-corpus/`), o mesmo do `aura-back`. Nenhum nome sobra e nenhum texto inofensivo é destruído além do aceito.
7. **Sem texto em log:** teste captura os logs de uma requisição e confirma que o texto do comentário não aparece.
8. **Paridade treino/serving:** diferença máxima entre PyTorch e ONNX abaixo da tolerância definida.
9. **Integridade do artefato:** manifesto com `sha256` divergente impede o carregamento do modelo.
10. **Quantização:** o INT8 reavaliado no `test_set` não perde mais que o limite acordado de F1 frente ao FP16.
## O que não testar
- Bibliotecas de terceiros (FastAPI, ONNX Runtime, PyTorch).
- Getters, tipos e mapeamentos triviais sem lógica.
