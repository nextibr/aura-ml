# contracts

Contratos compartilhados com o `aura-back`. Mudou aqui, mude lá no mesmo ciclo.

- `anonymization-corpus/cases.jsonl`: casos de teste de anonimização. Os dois repositórios precisam passar neles (ver abaixo).
- `openapi.json`: contrato HTTP exportado do FastAPI (`/health`, `/v1/anonymize`). `/v1/analyze` entra quando a rota existir. Gere com `uv run python serving/scripts/export_openapi.py`; `serving/tests/contract/test_openapi_contract.py` falha se o arquivo divergir do app.

Decisão da técnica de NER, risco residual de LGPD e gatilho de revisão: [`docs/anonymization-ner-decision.md`](../docs/anonymization-ner-decision.md).

## Corpus de anonimização (`anonymization-corpus/cases.jsonl`)

Um caso por linha, JSON válido, UTF-8 sem BOM, fim de linha LF. Só dados sintéticos: nenhum comentário, nome ou contato real.

| Campo | Obrigatório | Descrição |
| :--- | :--- | :--- |
| `id` | sim | Único no arquivo (`case-001`, `case-002`, ...). |
| `category` | sim | Uma de: `name_after_trigger`, `capitalized_first_name`, `beauty_term_not_name`, `emoji`, `masked_pii`, `no_name`, `multiple_names`. |
| `input` | sim | Texto **já mascarado pela etapa 1** (`maskPii` do back). É o que o `POST /v1/anonymize` recebe. |
| `expected` | sim | Texto esperado depois da etapa 2: nomes de pessoas trocados por `[nome]`. |
| `raw` | não | Texto bruto original, antes da etapa 1. Só documental: a anonimização do ML nunca o recebe. Presente nos casos com PII. |

Tokens da etapa 1 (iguais ao `piiMasking.ts` do back): `[email]`, `[link]`, `[documento]`, `[telefone]`, `[usuario]`. Token da etapa 2: `[nome]`.

Uso:

- **ML**: `anonymize(input) == expected` para todo caso, sem pular nenhum.
- **Back**: `maskPii(raw) == input` quando `raw` existe e, com um fake do ML que usa a tabela do corpus, o resultado final é `expected`.
