---
inclusion: fileMatch
fileMatchPattern: "{training,data-engine,contracts}/**"
---
# Ciclo de vida do modelo e dos dados
Fluxo completo, do dado ao deploy. Cada etapa é um comando separado, reproduzível e versionado.
```text
coletar (Retenção Zero) -> anonimizar -> validar schema -> rotular -> dividir -> treinar
   -> avaliar -> exportar ONNX -> quantizar -> reavaliar -> publicar no S3 -> deploy do serving
```
## Dados (`data-engine/`)
- Coleta, anonimização e validação são **etapas puras e separadas**, ligadas por um contrato (`schemas/interaction_schema.json`). Cada etapa lê e grava arquivos, sem estado escondido.
- O schema inclui um vínculo **pseudonimizado** de vídeo/produto para rastreabilidade, e regex de e-mail e CPF (pendência G do `requisitos.md`).
- Saída fica em `data-engine/data/` (ignorado pelo Git). Nunca versionar dado bruto.
- O papel do Apify (treino x ingestão sob demanda, `RF-036`) é decisão em aberto. Até lá, o `data-engine` só alimenta o **treino**.
## Rotulagem
- Taxonomia do MVP: **polaridade** (`positive`, `neutral`, `negative`). Emoções e ironia são evolução, não rotular agora.
- Escrever o **guia de anotação** (PT-BR) antes de rotular: definição de cada classe, exemplos, casos de borda (ironia, emojis sozinhos, spam, pergunta sem opinião).
- Dupla anotação em parte da amostra e medição de concordância (kappa). Meta de referência: `≥ 0,6` antes de escalar a rotulagem.
- Rótulo de **intenção** (dúvida, objeção, reclamação) só entra quando `RF-014` e `RF-037` tiverem técnica definida (ver `product.md`).
- Cada exemplo guarda `annotator_id` pseudonimizado e a versão do guia usada.
## Divisão dos dados
- `train_set`, `validation_set` e `test_set` com **seed fixa** e estratificação por rótulo.
- Dividir **por vídeo**, nunca por comentário solto, para não vazar contexto entre treino e teste.
- Deduplicar **antes** de dividir. O `test_set` é tocado só na avaliação final.
- Salvar o hash de cada conjunto no manifesto.
## Treino (`training/`)
- Roda **só** no servidor on-premise (GPU RTX ~12 GB, 32 GB RAM). Hiperparâmetros em `training/configs/*.yaml`, versionados. Nada de hiperparâmetro escondido no código.
- Modelo base: `neuralmind/bert-base-portuguese-cased` (BERTimbau). Seed, versão das libs, hash do commit e hash do dataset entram no manifesto.
- Treino usa o `core` para normalização de texto e mapa de rótulos (paridade com o serving).
- Limite de memória: batch e precisão (FP16) ajustados para caber em ~12 GB.
## Avaliação
- Métricas no `test_set`: **F1 macro**, acurácia, precisão e revocação **por classe**, matriz de confusão. Relatório em arquivo versionado junto do artefato.
- Gate de publicação (`RNF-011`): `F1 ≥ 0,75` e acurácia `≥ 80%`. Abaixo disso, não publica.
- Avaliar também em fatias: comentários curtos, só emojis, gírias, termos cosméticos. Registrar onde o modelo é fraco.
## Exportação e quantização
- Exportar para **ONNX** (FP16 e, se couber, INT8) e validar a **paridade** com o PyTorch.
- Reavaliar a versão quantizada no `test_set`. A queda de F1 frente ao FP16 precisa estar dentro do limite acordado.
- Medir latência p95 e memória no ARM (`t4g`) antes de promover. O resultado calibra `ML_MAX_BATCH_SIZE`.
## Artefato e versionamento
- Caminho no S3: `s3://{env}-aura-ml/{env}/aura/ml/<model>/<version>/` (ex.: `hml/aura/ml/bertimbau/v1.0.0/`).
- Conteúdo: `model.onnx`, `tokenizer.json` e `manifest.json`.
- `manifest.json` guarda: `model_version` (ex.: `bertimbau-ptbr-v1.0.0`), ordem dos rótulos, `sha256` dos arquivos, métricas, hash do dataset, hash do commit, seed, data de criação e a versão do guia de anotação.
- **Imutável**: nunca sobrescrever uma versão publicada. Semver: `MAJOR` troca de taxonomia ou dimensão do embedding, `MINOR` novo modelo compatível, `PATCH` correção sem mudar o comportamento.
- Mudar a dimensão do embedding (hoje 768, `vector(768)`) é mudança **incompatível** com o `pgvector` do backend. Avisar o backend antes.
- Promoção e rollback: o serving lê `ML_MODEL_VERSION` (SSM). Promover ou voltar é trocar o parâmetro e reiniciar o container, sem rebuild de imagem.
- O `model_version` vai em toda resposta da API e é gravado pelo backend em `sentiment_analyses` e `comment_embeddings`.
## Reprodutibilidade
- Mesmo commit + mesmo `config` + mesmo dataset + mesma seed devem reproduzir as métricas dentro de tolerância.
- Dependências travadas em `uv.lock`. Experimento sem registro (config, métricas, hash) não vira artefato publicado.
