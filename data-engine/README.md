# data-engine

Pipeline de dados A20: coleta (Apify, Protocolo Retenção Zero), anonimização LGPD e validação de schema.

A implementar (ver `.kiro/steering/ml-lifecycle.md` e `security-lgpd.md`).

- `schemas/`: `interaction_schema.json`, o contrato entre as etapas.
- `src/aura_data_engine/`: código do pacote. Entra no workspace `uv` quando ganhar o `pyproject.toml`.
- Saída em `data/` (ignorado pelo Git). Nunca versionar dado bruto.
