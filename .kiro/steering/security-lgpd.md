---
inclusion: fileMatch
fileMatchPattern: "**/*.py"
---
# Segurança e LGPD no ML
## Dados pessoais
- O serviço `serving` **só recebe texto já mascarado** pela etapa 1 do backend (`@handles`, links, e-mails, telefones, CPF e CNPJ). A etapa 2, neste repositório, remove **nomes** por NER em `/v1/anonymize`.
- O texto recebido fica **em memória**. Nunca é gravado em disco, fila, cache, métrica, URL, mensagem de erro nem log. Log registra no máximo `correlation_id`, `model_version`, contagem de itens e latência.
- Falha fechada: se o NER falhar, a rota devolve erro. Nunca devolve o texto original como se estivesse anonimizado.
- A anonimização é de melhor esforço. O risco residual (apelidos e gírias que parecem palavras comuns) fica registrado na documentação de LGPD.
- O corpus de teste de anonimização é **compartilhado** com o `aura-back` (`contracts/anonymization-corpus/`). Os dois repositórios precisam passar nele.
- Nenhum comentário real, dataset bruto ou rótulo de pessoa no repositório. `data-engine/data/`, `training/artifacts/` e os formatos de modelo estão no `.gitignore`.
## Dados de treino
- Todo dado só entra no treino **depois** de anonimizado e validado contra `interaction_schema.json`.
- Autor: só pseudônimo irreversível. O identificador original nunca sai do coletor.
- Coletores de terceiros (Apify, API do TikTok) seguem o **Protocolo Retenção Zero**: o dataset remoto é apagado em `try/finally` logo após a leitura (`RNF-020`). Teste cobre o caminho de erro.
- Respeitar o teto de amostragem por vídeo (200 a 300 comentários) e os termos de uso da fonte.
- Dataset rotulado fica no servidor on-premise ou no S3 privado, com acesso mínimo. Exclusão definitiva de um vídeo (`RF-032`) obriga remover seus exemplos dos datasets derivados que ainda não foram usados em modelo publicado, e o registro do que foi usado fica no manifesto.
## Artefatos de modelo
- Formatos permitidos: **ONNX** e `safetensors`. **Proibido** carregar `pickle`, `joblib` ou `torch.load` de origem externa (execução de código arbitrário).
- Todo artefato tem `manifest.json` com `sha256` de cada arquivo. O serving **verifica o hash** antes de carregar e recusa se divergir.
- Artefatos publicados são **imutáveis**. Corrigir significa publicar versão nova.
- Bucket `{env}-aura-ml` privado e versionado. O serving usa uma role **somente leitura**. Só o publicador de treino escreve.
## Superfície de ataque
- A API do ML **não é exposta** pelo Caddy. Só responde na rede interna do Docker. Sem CORS e sem autenticação por usuário (a confiança é a rede interna).
- Limites de entrada para evitar negação de serviço: máximo de comentários por lote (`ML_MAX_BATCH_SIZE`), máximo de caracteres por comentário, tamanho máximo do corpo.
- Toda entrada é validada com Pydantic na fronteira. Campos extras são rejeitados (`extra="forbid"`).
- `X-Correlation-Id` só é aceito no formato seguro (`[A-Za-z0-9._-]{1,64}`). Caso contrário, é gerado um novo.
- Sem `eval`, `exec`, `subprocess` com entrada externa nem `yaml.load` inseguro (use `yaml.safe_load`).
## Segredos e configuração
- Nenhum segredo no código, no repositório ou em log. Segredos chegam por SSM (`/{env}/aura/*`) como variáveis de ambiente.
- `main/config.py` valida tudo no boot. Falha de validação derruba o processo, com mensagem sem valor sensível.
- Credenciais AWS por role da instância (serving) e perfil OIDC (CI). Nunca chave fixa.
## Logs
- Logs em JSON para `stdout`, coletados pelo driver `awslogs` (`/aura/{env}/ml`). Sem gravação em disco.
- Todo log tem `correlation_id` e nível adequado. **Sem PII e sem texto de comentário.**
- Todo erro devolvido ao cliente inclui `correlation_id` (`RNF-014`).
## Dependências e imagem
- Versões travadas em `uv.lock`. Adicionar `pip-audit` ao CI quando o serving ganhar dependências de runtime.
- Imagem ARM64, usuário **não root**, sem compilador nem ferramentas de build na imagem final, e **sem `torch`**.
- Sem porta SSH. Acesso por SSM Session Manager.
