# Anonimização: decisão de NER e risco residual (LGPD)

Documentação interna. Registra a técnica usada na etapa 2 da anonimização (remoção de nomes de pessoas, `POST /v1/anonymize`), a justificativa e o risco que continua depois dela. Origem: decisão DD-09 do `design.md` da spec `ingestion-module` (aura-front) e requisito R9.10.

Todos os exemplos deste arquivo são sintéticos. Nenhum comentário, nome ou contato real.

## 1. Decisão

**Regras de contexto mais gazetteer de prenomes brasileiros, sem modelo neural, no MVP.** O modelo de NER só entra se o gatilho da seção 3 disparar.

### Comparação

| Critério | Regras + gazetteer | Modelo NER (spaCy `pt_core_news_sm` ou BERT NER em ONNX) | Híbrido |
| :--- | :--- | :--- | :--- |
| Memória na `t4g` | menos de 50 MB (lista de cerca de 5 mil prenomes) | 100 MB a 600 MB, dividindo a EC2 com `api`, `web`, `redis`, `caddy` e o modelo de polaridade | soma das duas |
| Latência | microssegundos por texto | dezenas de ms por texto no ARM | soma das duas |
| Precisão em PT-BR informal | boa para prenome capitalizado ou depois de gatilho ("sou a", "meu nome é", "oi, Maria"). Fraca para minúsculas e apelidos | melhor em contexto, mas treinado em texto formal (notícia). Cai com gírias, emojis e grafia livre | melhor cobertura |
| Risco de operação | baixíssimo. Sem modelo, sem `torch`, sem download | alto: pacote novo, versão do modelo, memória disputada com o BERTimbau | alto, e sem corpus rotulado para medir o ganho |
| Testabilidade | determinística, testada pelo corpus | depende de versão do modelo | mista |

### Justificativa

- Cabe sem risco na memória da `t4g`. O ONNX do BERTimbau já usa a maior parte dela.
- É determinística e testável pelo corpus (seção 6).
- Não exige download nem `torch`.
- A falha é conservadora: na dúvida, o texto é mascarado a mais. Falso positivo é aceito. Nome que escapa é o risco (seção 4).
- Não há corpus rotulado real para medir o ganho de um modelo ou de um híbrido. Adotar um agora seria escolher sem medida.

### Regras implementadas (DD-09)

1. Token capitalizado que está no gazetteer. Fora do início de frase quando também é palavra comum. Palavras da lista de exclusão ("Rosa", "Cristal", "Pérola" como cor ou produto) só são mascaradas com gatilho.
2. Sequência de 1 a 3 palavras capitalizadas depois de gatilho ("meu nome é", "me chamo", "sou a/o", "aqui é a/o", "falei com a/o", "oi,", "obrigada,").
3. Sobrenome logo depois de um prenome já mascarado.

Saída: o token `[nome]`.

## 2. Restrição do serving

O `serving/` roda em container ARM64 na EC2 `t4g`, usuário não root, nestas condições:

- sem `torch`, `transformers` nem CUDA;
- um único processo (um worker do Uvicorn);
- uma única instância do anonimizador, criada no startup (`main/container.py`) e compartilhada. O gazetteer é carregado uma vez, nunca por requisição e nunca no import (regra de arquitetura 9);
- endpoint `def` (threadpool), sem trabalho bloqueante em `async def`.

### Orçamento de memória e latência

Os números abaixo **não foram medidos**. O arquivo `names_pt_br.txt` ainda não existe no repositório.

| Item | Valor | Natureza |
| :--- | :--- | :--- |
| Tamanho do gazetteer em memória | cerca de 1 MB (set de 5 mil `str` em CPython: alguns centenas de KB a 1 MB) | **Estimativa.** O `design.md` diz "abaixo de 1 MB" no texto e "menos de 50 MB" no quadro. Os dois cabem no orçamento |
| Orçamento máximo do anonimizador (gazetteer, regras e estruturas auxiliares) | **50 MB** | **Orçamento (limite de projeto).** Vem do quadro do DD-09 |
| Latência por texto | microssegundos a poucos ms | **Estimativa** do DD-09 |
| Latência alvo de `POST /v1/anonymize` | p95 abaixo de 100 ms para um lote de `ML_MAX_BATCH_SIZE` (100) textos de 2.000 caracteres, sem contar rede | **Alvo proposto nesta tarefa.** Nem os requisitos nem o design fixam número. Precisa de confirmação |

Quando `names_pt_br.txt` existir (tarefa que o empacota), medir e substituir as estimativas: tamanho real do gazetteer em memória (por exemplo `tracemalloc` ou RSS antes e depois do carregamento) e p95 do lote máximo. Se a medição passar de 50 MB ou do alvo de latência, revisar esta decisão antes de seguir.

## 3. Gatilho de revisão (5%)

Reprodução fiel do `design.md`: o modelo de NER entra depois se o corpus mostrar perda relevante. O gatilho é **mais de 5% de nomes escapando num corpus real, medido em HML**.

Leitura direta do texto:

- A medida é a fração de nomes que escapam. Isso é diferente de contar textos com falha.
- O corpus precisa ser real. O `cases.jsonl` é sintético e não serve para disparar o gatilho.
- A medição é feita em HML.
- Ao disparar, reavalia-se a adoção de modelo (ou híbrido). O gatilho não decide sozinho qual das duas.

O `design.md` não define o denominador exato (nomes presentes no corpus), o tamanho mínimo da amostra nem quem anota os nomes. Ver "Pontos em aberto" no fim.

Mitigação prevista no design: o corpus cresce com casos reais anonimizados, e há revisão manual de uma amostra em HML antes de PRD.

## 4. Risco residual (LGPD)

A etapa 2 **não garante** remover todo nome de pessoa. Fica o risco nos casos abaixo. A etapa 1 (no back) já removeu `@handles`, e-mails, links, documentos e telefones.

### Apelidos e nomes de perfil

Não estão no gazetteer e não têm gatilho. Podem permanecer.

- Apelido: `a Japa do salão me atendeu super bem` (sintético). "Japa" identifica uma pessoa no contexto e não é prenome.
- Nome artístico sem arroba: `Dani Makes ensinou essa técnica` (sintético).

### Gírias e nomes em minúsculas

Sem capitalização, a regra 1 não pega. Só é mascarado se houver um gatilho conhecido.

- `fala com a mari que ela indica` (sintético).
- `o ju me mandou o link` (sintético).

### Outros

- **Nome que é palavra comum** ("Rosa", "Flor", "Luz"). Usado como cor ou produto, pode ser mascarado sem necessidade (falso positivo, aceito). Em posição sem gatilho, pode escapar.
- **Nomes estrangeiros ou raros** ausentes do gazetteer.

### Mitigação

- Falha fechada: se as regras ou o gazetteer não carregaram, a API responde `503` (`ANONYMIZER_UNAVAILABLE`) e nunca devolve texto não processado como se estivesse anonimizado (R9.6).
- O corpus cresce com casos reais já anonimizados.
- Revisão manual de uma amostra em HML antes de PRD.
- Gatilho de 5% (seção 3).

## 5. O texto recebido nunca vai para log, exceção, métrica ou corpo de erro

Regra do R9.3, sem exceção. Vale para o texto inteiro e para qualquer trecho dele, incluindo o texto **já anonimizado** e o texto de teste.

- **Log:** registrar só `correlation_id`, rota, status, quantidade de itens, duração e tipo da exceção. Nunca `text`, `input`, a saída da anonimização, nem `repr` do corpo da requisição.
- **Exceção:** a mensagem de uma exceção nunca carrega texto. Erros de domínio levam código e dados estruturais (por exemplo, o índice do item, nunca o conteúdo). Falha inesperada vira `500 INTERNAL_ERROR`, com log do tipo da exceção sem a mensagem, porque a mensagem pode conter texto.
- **Métrica:** só contagens, durações e códigos. Nenhum rótulo (label) derivado do texto.
- **Corpo de erro:** `{ "error": { "code", "message", "correlation_id" } }`. O `message` é técnico e fixo. O handler de `RequestValidationError` remove o campo `input` do detalhe do erro 422, porque o Pydantic ecoa o valor recebido.
- **Testes e CI:** os testes que verificam isso usam texto sintético com marcador único e conferem que ele não aparece em logs capturados, mensagens de exceção nem corpos de erro.

## 6. Como o corpus é usado

Arquivo: `contracts/anonymization-corpus/cases.jsonl`, compartilhado entre `aura-ml` e `aura-back`. O formato dos campos está em `contracts/README.md`.

- **ml:** para todo caso, `anonymize(input) == expected`. Nenhum caso ignorado nem marcado como falha esperada (R9.2).
- **back:** `maskPii(raw) == input` quando `raw` existe. Com um fake do ML que usa a tabela do corpus, o resultado final é `expected`.
- Os dois repositórios leem o **mesmo arquivo**. Mudar um caso exige mudar os dois lados no mesmo ciclo.
- O corpus é sintético. Caso novo vindo de dado real só entra depois de anonimizado e sem nenhum dado pessoal.
- Um caso que revela nome escapando vira caso do corpus e correção das regras ou do gazetteer.

## Pontos em aberto

- Denominador, tamanho mínimo da amostra e quem anota os nomes na medição de 5% em HML.
- Confirmar o alvo de latência proposto na seção 2.
- Medir memória e latência reais quando `names_pt_br.txt` existir.
- Divergência de nomes de campo do corpus entre `design.md` (`raw`, `masked`, `expected`) e `contracts/README.md` (`input`, `expected`, `raw` opcional). Este documento segue o `contracts/README.md`, que descreve o arquivo real.
