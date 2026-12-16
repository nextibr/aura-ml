# AURA ML (`nextibr/aura-ml`)

Camada de NLP/IA da plataforma **AURA**: dados, treinamento e inferência em Python 3.12.
O repositório está em fase de **estrutura base**: pastas, regras de arquitetura, CI e steering prontos, sem lógica de negócio ainda.

## Onde ler

As regras do projeto ficam em `.kiro/steering/` (PT-BR):

| Arquivo | Assunto |
| :--- | :--- |
| `product.md` | Escopo do ML, requisitos, decisões em aberto |
| `architecture.md` | Camadas, estrutura de pastas, contrato HTTP com o backend |
| `clean-code-solid.md` | SOLID, padrões de projeto, tipagem, erros, desempenho |
| `naming-conventions.md`, `code-language.md` | Nomes, idioma e glossário |
| `testing.md` | Pirâmide de testes e testes obrigatórios |
| `security-lgpd.md` | LGPD, artefatos, superfície de ataque |
| `ml-lifecycle.md` | Dados, rotulagem, treino, avaliação, versionamento do modelo |
| `git-workflow.md`, `new-feature.md` | Branches, commits e passo a passo de módulo novo |

## Estrutura

```text
aura-ml/
├── .kiro/steering/       # regras do projeto
├── contracts/            # contratos compartilhados com o aura-back
├── core/                 # domínio e casos de uso (Python puro)
│   └── src/aura_core/{shared/kernel, analysis, anonymization, testing}
├── serving/              # API interna FastAPI + ONNX (container ml:8000)
│   └── src/aura_serving/{main, shared, analysis, anonymization}
├── training/             # treino on-premise na GPU RTX (a implementar)
├── data-engine/          # coleta, anonimização e schema A20 (a implementar)
└── .github/workflows/    # ci.yml, deploy-hml.yml, deploy-prd.yml
```

Dentro de cada módulo vale `presentation -> application -> domain <- infrastructure`.
`core` guarda `domain` e `application`. `serving` guarda `presentation`, `infrastructure` e `main`.

## Desenvolvimento

```bash
uv sync --all-packages
uv run pytest
uv run ruff check .
uv run mypy core/src serving/src
uv run lint-imports        # fronteiras de arquitetura
```

Build da imagem (o contexto é a raiz, porque `serving` depende de `core`):

```bash
docker build -f serving/Dockerfile -t aura-ml:dev .
```

O deploy só roda quando `serving/src/aura_serving/main/create_app.py` existir.

> **FinOps e memória na EC2:** a imagem de `serving` não instala `torch` nem CUDA. Só ONNX Runtime e dependências leves, para caber na `t4g.small` (HML) e `t4g.medium` (PRD).
