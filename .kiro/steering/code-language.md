---
inclusion: always
---
# Idioma
## Em inglês
- Nomes de arquivos, pastas, pacotes, classes, funções, variáveis, tipos e constantes.
- Comentários e docstrings.
- Nomes e descrições de testes (`def test_returns_insufficient_evidence_when_...`).
- **Mensagens de commit e nomes de branch** (ver `git-workflow.md`).
- Descrições de PR.
- Códigos de erro (`code: "BATCH_TOO_LARGE"`), valores de enum, campos do JSON da API.
- Logs estruturados (chaves e mensagens).
- Chaves de config, hiperparâmetros e nomes de métricas.
## Em português (PT-BR)
- Os arquivos de steering e a documentação interna do time.
- Guia de anotação e instruções para quem rotula dados.
## Texto para o usuário final
O ML **não monta texto de interface**. A API devolve `code` estável em inglês, `message` técnica em inglês e `correlation_id`. Quem traduz para PT-BR é o front.
## Glossário (PT-BR na documentação, inglês no código)
Mesmo glossário do `aura-back` e do `aura-front`. Um conceito, um nome. Em Python, `snake_case`.
| Documentação (PT-BR) | Código (inglês) |
| :--- | :--- |
| Comentário | `comment` |
| Comentário anonimizado | `anonymized_comment` (tipo `AnonymizedText`) |
| Id do comentário de origem | `record_id` |
| Polaridade | `polarity` (`positive`, `neutral`, `negative`) |
| Grau de confiança | `confidence` |
| Distribuição de probabilidade por rótulo | `scores` |
| Embedding | `embedding` |
| Dúvida / objeção | `objection` |
| Reclamação | `complaint` |
| Tema | `theme` |
| Evidência insuficiente | `insufficient_evidence` |
| Evidência / comentário de origem | `evidence` |
| Sugestão | `suggestion` |
| Vídeo / postagem | `video` |
| Lote de análise | `analysis_job` (no backend). Aqui, `batch` |
| Modelo / versão do modelo | `model`, `model_version` |
| Artefato do modelo | `artifact` |
| Manifesto do artefato | `manifest` |
| Rótulo / anotação | `label`, `annotation` |
| Guia de anotação | `annotation_guide` |
| Conjunto de treino, validação, teste | `train_set`, `validation_set`, `test_set` |
| Avaliação | `evaluation` |
| Exportação do modelo | `export` |
| Retenção Zero | `zero_retention` |
| Id de correlação | `correlation_id` |
Ao surgir um conceito novo, adicione-o a esta tabela (e ao glossário do backend) antes de nomeá-lo no código.
