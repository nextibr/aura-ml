# training

Treino on-premise do BERTimbau na GPU RTX (~12 GB). **Não** roda na EC2 nem no CI.

A implementar (ver `.kiro/steering/ml-lifecycle.md`): dataset e divisão, treino, avaliação (`F1 ≥ 0,75`, acurácia `≥ 80%`), exportação ONNX, quantização, publicação do artefato versionado no S3.

- `configs/`: hiperparâmetros em YAML, versionados.
- `src/aura_training/`: código do pacote. Entra no workspace `uv` quando ganhar o `pyproject.toml`.
- Depende de `aura_core` para normalização de texto e mapa de rótulos, igual ao serving.
