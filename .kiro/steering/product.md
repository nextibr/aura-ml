---
inclusion: always
---
# Produto AURA (contexto para o ML)
**AURA** (*Affective Understanding & Response Analysis*) é uma plataforma SaaS da NextiBR que analisa comentários de redes sociais com NLP e transforma o resultado em decisões práticas. Este repositório (`aura-ml`) é a camada de **dados, treinamento e inferência** de NLP.
## Fonte de verdade
`requisitos.md` **v0.4**, em `../aura-back/.docs/backlog/requisitos.md`. Em caso de conflito com outro documento, vale o `requisitos.md`.
Estão desatualizados em alguns pontos: `prd.md` (previsão no MVP, F1 `0,80`), `plan.md`, `data-model.md`, `user-journey.md` e o README antigo deste repositório.
O steering do `aura-back` (`.kiro/steering/`) define o contrato com este serviço. Se houver conflito, o contrato do backend vale até ser renegociado nos dois lados.
## Persona do MVP
Creator/afiliada solo de beleza no TikTok Shop. Comentários em **PT-BR**, com gírias, emojis e termos cosméticos.
## O que o ML entrega no MVP
| Capacidade | Requisito | Onde fica |
| :--- | :--- | :--- |
| Polaridade (`positive`, `neutral`, `negative`) com confiança, via BERTimbau | `RF-013` | módulo `analysis` |
| Embedding por comentário (768d, opcional na resposta) para `pgvector` | `RF-013`, `data-model.md` | módulo `analysis` |
| Anonimização de **nomes** por NER (etapa 2 da anonimização) | `RF-011` | módulo `anonymization` |
| Pipeline de dados A20: coleta com Retenção Zero, anonimização, validação de schema | `RF-011`, `RNF-020` | `data-engine/` |
| Treino, avaliação, exportação ONNX e publicação versionada no S3 | `RF-013`, `RNF-003`, `RNF-011` | `training/` |
## Fora do escopo do ML (por ora)
- Agrupamento de dúvidas, objeções e reclamações (`RF-014`, `RF-037`) e sugestões (`RF-023`): **decisão em aberto** sobre quem calcula (backend a partir de embeddings, ou ML). Não criar módulo antes de decidir.
- Previsão de aceitação ou rejeição (`RF-018`), seis emoções e ironia, fine-tuning por cliente, resposta automática, áudio, vídeo e imagem. Se uma tarefa pedir algo disso, avise antes.
## Regras de produto que afetam o ML
- **Evidência insuficiente é resultado válido** (`RF-029`). O limiar é configurável e a decisão é do backend. O ML devolve os sinais, nunca uma conclusão forçada.
- **Rastreabilidade** (`RF-030`): todo resultado devolve o `record_id` recebido, sem alterar nem descartar itens em silêncio.
- Nunca prometer impacto em vendas nem prever compras (`RF-035`).
- Limite de amostragem por vídeo configurável, entre 200 e 300 comentários (`RNF-020`).
- Meta de NLP: `F1 ≥ 0,75` e acurácia `≥ 80%` em dataset de validação PT-BR (`RNF-011`). O `0,80` de documentos antigos está superado.
- Todo erro devolvido leva `correlation_id` (`RNF-014`).
## Decisões em aberto que afetam o ML
| Decisão | Impacto |
| :--- | :--- |
| Corpus rotulado de 50 mil textos **não existe**. Quem rotula, quantos e com qual guia | Bloqueia o treino |
| Taxonomia de rótulos: MVP em polaridade. Emoções são evolução. Intenção (dúvida, objeção, reclamação) ainda sem técnica | `RF-014`, `RF-037` |
| Quem agrupa temas e gera sugestões | Define se há novos módulos aqui |
| Embedding: BERTimbau base ou fine-tunado | `comment_embeddings`, versão do modelo |
| Inferência ONNX INT8 no ARM (`t4g`) cabe em memória e latência | Benchmark na Sprint 2 |
| Técnica de NER para nomes (modelo, regras ou híbrido) | `/v1/anonymize` |
## Referências
`../aura-back/.docs/backlog/` (`requisitos.md`, `data-model.md`, `plan.md`, `quickstart.md`), `../aura-back/AGENTS.md` (convenções AWS, CI/CD e FinOps) e `../aura-back/.kiro/steering/`.
