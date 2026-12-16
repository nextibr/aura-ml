---
inclusion: fileMatch
fileMatchPattern: "**/*.py"
---
# Clean code, SOLID e padrões de projeto
## SOLID aplicado ao ML
| Princípio | Como aplicar |
| :--- | :--- |
| **S** Responsabilidade única | Rota traduz HTTP, caso de uso orquestra, adaptador executa o modelo, `rules.py` decide. Um motivo para mudar por arquivo. |
| **O** Aberto/fechado | Capacidade nova entra por nova implementação de porta (ex.: `QuantizedOnnxSentimentAnalyzer`, `SageMakerSentimentAnalyzer`), sem editar o caso de uso. |
| **L** Substituição de Liskov | Toda implementação de porta cumpre o contrato, inclusive ordem, tamanho da saída e erros. `OnnxSentimentAnalyzer` e `FakeSentimentAnalyzer` devolvem os mesmos tipos. |
| **I** Segregação de interfaces | Portas pequenas, por necessidade do consumidor: `SentimentAnalyzer` não sabe baixar artefato, `ArtifactStore` não sabe classificar. Evitar `ModelService` gigante. |
| **D** Inversão de dependência | O caso de uso depende de `Protocol`, nunca de `onnxruntime`, `boto3` ou `transformers`. As dependências chegam pelo construtor, montadas em `main/container.py`. |
## Padrões de projeto usados (e quando)
| Padrão | Uso aqui |
| :--- | :--- |
| **Ports & Adapters** | Todo acesso a modelo, S3, disco e rede passa por porta + adaptador. |
| **Strategy** | Algoritmos trocáveis atrás de uma porta (classificador ONNX FP16 ou INT8, NER por regra ou por modelo). |
| **Factory** | `main/container.py` e funções `build_xxx` escolhem a implementação a partir da `Settings`. |
| **Pipeline** | Pré-processamento e anonimização como passos pequenos e ordenados, cada um uma função pura. |
| **Adapter** | Traduz tipos de biblioteca (arrays do ONNX) para tipos de domínio. O `numpy` não sai da infraestrutura. |
| **Null Object / Fake** | `FakeSentimentAnalyzer` para testes. Nada de `mock.patch` de módulo. |
Evitar: Singleton (use o container), herança de implementação, God class (`Analyzer`, `Manager`), `utils.py`, e padrão sem problema real (YAGNI).
## Funções, classes e arquivos
- Funções pequenas, uma tarefa só, até 3 parâmetros posicionais. Acima disso, use argumentos nomeados (`*`) ou um objeto.
- `rules.py` contém funções **puras**: sem I/O, sem relógio, sem aleatoriedade. Hora entra pela porta `Clock`.
- Caso de uso com mais de ~80 linhas: extrair regra para `domain/` ou dividir.
- Classe com mais de ~200 linhas: dividir por responsabilidade.
- Retorno antecipado (*early return*) em vez de `if` aninhado.
- Sem números e strings mágicos. Dê nome à constante e, se configurável, leia de `Settings`.
- Sem código morto, sem `print`, sem comentário que repete o código. Comentário explica o **porquê** (regra LGPD, decisão de modelo).
- Composição antes de herança.
## Tipagem (Python 3.12)
- `mypy --strict` no CI. Todo parâmetro e retorno tem tipo. Sem `Any` solto. Use `object` e estreite, ou `TypeVar`.
- Entidades e value objects: `@dataclass(frozen=True, slots=True)`. Imutáveis por padrão.
- Portas: `typing.Protocol`. Sem `ABC` quando não há código compartilhado.
- Garantias de domínio com `NewType` (`RecordId`, `AnonymizedText`, `ModelVersion`). Misturar ids diferentes falha no `mypy`.
- Enums como `StrEnum` (`Polarity`). Uniões discriminadas e `match` em vez de flags soltas.
- Coleções públicas imutáveis: `tuple` e `Sequence` em retorno, não `list` mutável compartilhada.
- `numpy` e `torch` não aparecem em assinaturas de `domain` nem `application`.
## Tratamento de erro
- Erros previsíveis do domínio são **valor**: `Result[T, DomainError]` (`Ok` e `Err`, em `shared/kernel/result.py`).
- Falha de infraestrutura (modelo ausente, S3 fora, sessão ONNX quebrada) lança **exceção tipada**. O handler global traduz para `503` ou `500`.
- Sem `except:` nu nem `except Exception` que engole o erro. Se capturar, trate, converta ou relance com `raise ... from exc`.
- Rota não monta resposta de erro à mão. O handler global converte `code` e `correlation_id`.
## Desempenho e concorrência
- Sessão ONNX criada **uma vez** no startup e reaproveitada. Threads (`intra_op_num_threads`) vêm de `Settings`.
- Inferência em **lotes** (`batch`) com tamanho máximo configurável. Sem laço chamando o modelo um comentário por vez.
- Endpoint de inferência é `def`, não `async def`. Nada de chamada bloqueante dentro de `async def`.
- Toda chamada externa (S3) tem timeout e retry com backoff, configurados no adaptador.
- Medir antes de otimizar. Mudança de desempenho traz o número (latência p95, memória).
## Revisão
Antes de abrir PR, confirme:
- Nenhuma regra de negócio em rota, adaptador ou script de treino.
- `uv run lint-imports`, `ruff`, `mypy` e `pytest` passam.
- Nomes revelam intenção e seguem `naming-conventions.md`.
