# PRD E2 — Ingestion

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 13/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E2** (§13.1), requisitos RF-01 a RF-06 (§7.1) e RF-27 (só `ingest`, §7.5), RNF-02, RNF-03, RNF-07, risco R6, decisões D1 a D3, D14, D18, D19, D20 |
| Pré-requisitos | E0 ([PRD-E0-fundacao.md](PRD-E0-fundacao.md)) e E1 ([PRD-E1-armazenamento.md](PRD-E1-armazenamento.md)) concluídas (tags `e0-fundacao` e `e1-armazenamento`) |
| Branch | `e2/ingestion`, criada a partir de `feat/memoria-llm` (tag `e2-ingestion` no commit de merge) |
| Status | **E2 concluída** (13/12/2026): M2.5 aprovada e Definition of Done assinada pelo responsável (“eu removi readme.md. remova do planejamento, não é para implementar readme. restante está aprovado”); merge `de27679` em `feat/memoria-llm` e tag `e2-ingestion`. Antes: M2.5 aprovada e Definition of Done assinada (13/12/2026). |

---

## 1. Objetivo

Responder à pergunta da E2: **“Um `event` vira `memory` com `trigger`s literais?”**

A E1 deixou o armazenamento: `events`, `heads`, `memories` e `triggers` no SQLite, `add_event` e
`create_head` (uma transação cada), `ids_for_title` e o `check` com 8 `code`s. Falta o que põe
dados lá dentro: o cliente LLM, a extração de `title`s e `trigger`s, a conferência literal dos
`excerpts` e o comando `ingest`. Ao fim deste PRD:

```
llm-memory ingest evento.txt --source chat --occurred-at 2026-12-13T10:00:00-03:00
# ingested event 12: memories 31, 32
```

1. **lê** o texto do `event` (arquivo ou `-` para a entrada padrão) e o normaliza (fim de linha
   `\n`, NFC; D-E2-2);
2. **extrai** com o LLM (Claude Haiku 5.5, D18) de 1 a N `memory`, cada uma com um `title` em
   inglês e a lista de `excerpts` literais (RF-02, RF-03);
3. **confere** cada `excerpt` contra o texto do `event`; pede nova seleção até 2 vezes e descarta
   a `memory` que continuar sem `excerpts` literais (RF-04; D-E2-5 (D20));
4. **grava** o `event` e os `head`s `pending` numa única transação, depois de todas as chamadas ao
   LLM (D-E2-1); nenhum `event` fica sem `memory`;
5. **avisa** quando um `title` novo é igual ao de um `head` existente (`ids_for_title`, D-E1-17),
   sem outro efeito: quem trata é a `consolidation` (E3).

A E2 **não** consolida (`merge`, `supersede`, `branch`, `late event`, `new root`) nem detecta
“modificação explícita” para disparar a `consolidation` na `ingestion` (RF-07, D-E2-6). Isso é E3.
Nem expõe `ingest_event` por MCP: isso é E4.

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 13/12/2026 | Consequência para este PRD |
|---|---|---|
| Armazenamento | E1 concluída: `Store.add_event`, `Store.create_head(title, triggers=…)`, `ids_for_title`, `check` com 8 `code`s; esquema v1 | A E2 acrescenta uma operação de gravação conjunta (D-E2-1) e um `code` no `check`, sem mudar o esquema |
| CLI | `check` real; `ingest`, `consolidate`, `serve` respondem “not implemented (E2–E4)” com código 2 | `ingest` passa a real; a mensagem dos esqueletos vira “(E3–E4)” |
| Configuração | Só `LLM_MEMORY_HOME`; `ANTHROPIC_API_KEY` reservada para a E2 e não lida | A chave continua não lida pelo projeto: o SDK a resolve (D-E2-3, RNF-03); entra `LLM_MEMORY_EXTRACTION_MODEL` (D-E2-8) |
| Dependências | `dependencies = []` no `pyproject.toml`; dev: `pytest`, `pytest-cov`, `ruff` | Entra o SDK `anthropic` (D-E2-3) |
| Testes | Cobertura mínima 90% (`--cov-fail-under=90`); marcador `slow` | Mantidos; testes da E2 sem rede (RNF-02) |
| Credenciais nesta máquina | `ANTHROPIC_API_KEY` ausente; CLI `ant` ausente | A M2.1 e o ensaio real dependem de o responsável configurar a credencial (D-E2-4 (D19)) |

### 2.2 Medições sem custo (13/12/2026)

Scripts descartáveis em `<rascunho>/e2/` (`medir.py` e um ambiente virtual só para medir o SDK);
nenhuma chamada à API.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **Gravar é barato** | 1 `add_event` + 3 `create_head` (4 transações, `synchronous=FULL`): 16,8 ms por `event` | O custo está na API, não no disco; uma transação a mais ou a menos não pesa na escolha de D-E2-1 |
| 2 | **`event` sem `memory` passa despercebido** | `add_event` seguido de queda (ou de recusa de todos os `title`s) deixa um `event` sem `trigger`; `check` devolve `[]` (nenhum dos 8 `code`s cobre) | D-E2-1: `event` e `head`s numa transação só, e `code` novo `event_without_trigger` no `check` |
| 3 | **O armazenamento aceita `trigger` sem trecho** | `create_head(..., triggers=[Trigger(e, ())])` grava `excerpts = []` sem erro | Um `trigger` vazio não justifica nada (RF-03, D2): a gravação conjunta recusa lista vazia e trecho vazio (§5.5) |
| 4 | **`\r` já não é problema do armazenamento** | `excerpt` `"Ana disse:\r\nvou"` gravado e lido sem erro (o formato `.md` que o recusava saiu em D-E1-16) | O risco “`\r\n` no `event`” da E1 vira só questão de comparação literal: o LLM tende a devolver `\n`; D-E2-2 normaliza o `event` antes de gravar |
| 5 | **NFD não é trecho de NFC** | `"Café"` em NFD não é substring de `"Café"` em NFC | D-E2-2: `event` e `excerpts` em NFC antes de comparar; a comparação é exata depois disso |
| 6 | **SDK oficial** | `anthropic` 2.20.0: 16 pacotes instalados (inclui `pydantic` e `httpx2`), 31 MB; tem `messages.parse`, `output_config` (saída estruturada por JSON Schema), `count_tokens`, `max_retries` (padrão 2) | D-E2-3: primeira dependência de execução; saída estruturada em vez de ferramenta forçada |
| 7 | **Preço do Haiku 5.5** | US$ 0,10 por milhão de *tokens* de entrada e US$ 0,50 de saída (até 100 mil *tokens* de entrada; o dobro acima); raciocínio adaptativo ligado por padrão, cobrado como saída | Estimativa: ≈ 2 mil *tokens* de entrada e ≈ 1,5 mil de saída por `event` comum ≈ US$ 0,001; 1.000 `event`s ≈ US$ 1. Limite de tamanho do `event` em D-E2-9 |
| 8 | **Sem credencial nesta máquina** | `ANTHROPIC_API_KEY` ausente; `ant` ausente | O responsável configura a credencial antes da M2.1; o projeto nunca a lê nem a grava (RNF-03) |

### 2.3 Medições da M2.1 (13/12/2026)

Scripts descartáveis em `<rascunho>/e2/` (`gerar_eventos.py`, `medir_api.py`, `medir_api_final.py`); 20 `event`s sintéticos (M2.1.1); credencial lida do `.env` pelo script, sem exibi-la. Gasto: US$ 0,0030 (`effort` `low`) + US$ 0,0041 (`medium`) + US$ 0,0005 (*prompt* ajustado, 3 `event`s) = **US$ 0,0076**.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 9 | **O Haiku 5.5 copia literalmente** | `low`: 61 de 61 `excerpts` literais na 1.ª resposta; `medium`: 64 de 64; 0 novas tentativas nos 20 `event`s (inclui `\r\n`, NFD, aspas tipográficas, espaços repetidos, tabulação, erros de digitação, emoji) | R6 menor que o esperado; D-E2-5 (2 novas tentativas) mantida, mas o caminho da nova tentativa só é exercitado pelo `FakeClient` (M2.3); observar no ensaio da M2.5 |
| 10 | **`effort` `low` basta** | `low`: 3,05 `memory` por `event`, mediana 680 *tokens* de entrada e 146 de saída, 1,6 s (máx. 2,4 s), US$ 0,00015 por `event`; `medium`: 3,15 `memory`, 174 de saída (+19%), 1,7 s (máx. 4,6 s), US$ 0,0002; todos `end_turn` | `effort` = `low` (§5.4); custo real ≈ 7 vezes abaixo da estimativa do achado 7 |
| 11 | **`title`s bons, com dois desvios** | 59 de 61 `title`s (`low`) são frases simples em inglês que se sustentam sozinhas; desvios: `event` com erros de digitação gerou 3 `title`s em português (D14) e `event` em primeira pessoa gerou “The speaker …” (3) | *Prompt* ajustado: “always in English” e “The user” para o autor sem nome; rodado de novo nos 3 `event`s afetados: 0 desvios (achado 12) |
| 12 | **Ajuste do *prompt* resolve** | 3 `event`s, `low`: 11 `title`s em inglês, primeira pessoa como “The user …”, 0 `excerpts` não literais | *Prompt* final na §5.5 |
| 13 | **`event` irrelevante ainda vira `memory`** | “Hoje choveu bastante…” → 1 `memory` (“It rained a lot today and traffic was bad.”), porque o *prompt* pede ao menos uma (RF-02: de 1 a N) | Mantido, coerente com RF-02; a `consolidation` (E3) e a E5a dizem se isso atrapalha |


### 2.4 Medições da M2.5 (13/12/2026)

Scripts descartáveis em `<rascunho>/e2/` (`ensaio_cli.sh`, `ensaio_lib.py`, `consulta.py`, `busca.py`); mesmos 20 `event`s da M2.1; `claude-haiku-5-5`; credencial do `.env`, nunca exibida.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 14 | **A CLI real funciona nos 20 `event`s** | 20 de 20 com código 0, 59 `memory` (1 a 6 por `event`), `stderr` vazio (nenhum aviso de `title` repetido, pasta nova), 5,1 a 7,5 s por `event` (113 s no total, incluindo a partida do `uv` e do Python, ≈ 3,9 s por execução) | Critério de saída da E2 atendido também fora dos testes roteirizados |
| 15 | **Biblioteca e CLI dão o mesmo resultado em contagem** | `ingest()` sobre a mesma lista: as mesmas `memory` por `event` (59), 0 descartes, 1,1 a 4,0 s por `event` (37 s no total); `check` limpo e consulta somente leitura idênticos nas duas pastas | A CLI só soma a partida do processo; nada a mudar |
| 16 | **O caminho da nova tentativa foi exercitado de verdade** | `event` 6 (aspas tipográficas): 2 chamadas, 1.647 *tokens* de entrada e 456 de saída (ante 1 chamada na M2.1); nenhum descarte, `excerpts` finais literais; os outros 19: 1 chamada | A resposta do LLM não é determinística: D-E2-5 (2 novas tentativas) se justifica; a CLI não imprime chamadas nem *tokens*, então a nova tentativa na rodada da CLI (7,5 s no `event` 6) só se infere pelo tempo |
| 17 | **Custo** | Biblioteca: 16.850 *tokens* de entrada e 3.406 de saída = US$ 0,00339 (≈ US$ 0,00017 por `event`); CLI estimada em US$ 0,00339; M2.1: US$ 0,0076 | Total ≈ US$ 0,0144 de US$ 2,00 (0,7%); teto da tarefa (US$ 0,50) intacto |
| 18 | **Literalidade e integridade** | 59 `trigger`s, 59 `excerpts`, 59 literais (substring do `text`), 0 não literais, 0 `event` sem `trigger`, 59 `head`s todos com `consolidated` = 0, 0 `title`s repetidos; descartes 0 de 59 propostas | Taxa de descarte 0% neste ensaio (R6 não se materializou) |
| 19 | **Suíte e credencial** | 523 testes (9 `slow`), 100% de cobertura: 35 s em 3.13 e 70 s em 3.12; credencial: 0 ocorrências em `src/`, `tests/`, `README.md`, `docs/`, `WORKLOG.md`, nos dois `memory.db`, no rascunho e em `git log --all -p` (2.061.321 bytes); `.env` ignorado e nunca no histórico | Critérios da M2.5.3 atendidos |


## 3. Escopo

**Dentro**
- Cliente LLM (`llm.py`): real, sobre o SDK `anthropic`, e falso, com respostas roteirizadas para
  os testes (RNF-02).
- Normalização do texto do `event` (D-E2-2) e validação de `occurred_at` e `source` (§5.3).
- Extração de `title`s e `excerpts` com saída estruturada, conferência literal, novas tentativas e
  descarte (RF-02 a RF-04, D-E2-5).
- Operação de gravação conjunta `event` + `head`s `pending` numa transação (D-E2-1), com recusa de
  `trigger` vazio; `code` `event_without_trigger` no `check`.
- Aviso de `title` igual ao de `head` existente (RF-06 como redefinido por D-E1-17).
- Comando `ingest` na CLI, ajuda, códigos de saída. ~~README.~~ ***Removido pelo responsável em 13/12/2026*** *(sem README no projeto).*
- Ensaio real dentro do orçamento (D-E2-4 (D19)).

**Fora**
- Consolidação e detecção de modificação explícita na `ingestion` (RF-07, RF-08 a RF-15): E3
  (D-E2-6).
- `ingest_event` por MCP e as ferramentas de leitura: E4.
- Medição contra a memória plana e o LongMemEval: E5a.
- Lote de `event`s num comando só (vários arquivos, Message Batches): fora do PRD mãe; reavaliar na
  E5a se o custo pedir.

## 4. Princípios

1. **Nada é gravado antes de o LLM terminar.** Todas as chamadas e conferências acontecem com o
   texto em memória; só o resultado final vai para o SQLite, numa transação (D-E2-1).
2. **Literal quer dizer igual.** Depois da normalização do `event` (D-E2-2) e da NFC do `excerpt`,
   o `excerpt` é substring exata do texto gravado; sem comparação aproximada nem correção pelo
   código (D2).
3. **Nenhuma chamada real em teste.** O cliente falso substitui o real em toda a suíte; os testes
   da `ingestion` bloqueiam a rede (RNF-02).
4. **A credencial não aparece em lugar nenhum.** O SDK resolve `ANTHROPIC_API_KEY`; o projeto só a
   copia do `.env` para o ambiente quando ela falta (D-E2-3, variante); nenhuma mensagem, log ou
   arquivo do projeto a contém (RNF-03).
5. **Mensagens sem conteúdo.** Erros e avisos citam `id`s, contagens e posições, nunca o texto do
   `event`, de um `excerpt` ou de um `title` (como no `check`, §5.11 da E1).

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/
├── llm.py                     LLMClient (protocolo), AnthropicClient, FakeClient
├── ingestion/
│   ├── text.py                normalize_event_text (D-E2-2), limites (D-E2-9)
│   ├── extract.py             prompt, JSON Schema, chamada, novas tentativas (D-E2-5)
│   ├── verify.py              conferência literal dos excerpts
│   └── ingest.py              ingest(store, client, text, ...) -> IngestResult
├── storage/db.py              + add_event_with_heads (D-E2-1)
├── storage/check.py           + event_without_trigger
├── config.py                  + extraction_model (D-E2-8)
└── cli.py                     ingest real
```

Nomes são indicativos; o critério é que cada responsabilidade tenha módulo e testes próprios
(`tests/ingestion/`, `tests/test_llm.py`).

### 5.2 Configuração

| Variável | Obrigatória | Padrão | Regra |
|---|---|---|---|
| `LLM_MEMORY_HOME` | sim | — | Como na E0/E1 |
| `LLM_MEMORY_EXTRACTION_MODEL` | não | `claude-haiku-5-5` (D18) | Texto não vazio, sem espaços; o valor não é conferido contra uma lista (o SDK recusa modelo inexistente com erro claro) |
| `ANTHROPIC_API_KEY` | para `ingest` | — | Resolvida pelo SDK. *D-E2-3 (variante do responsável):* se a variável não estiver definida, o `ingest` a lê do arquivo `.env` na raiz do repositório (linha `ANTHROPIC_API_KEY=…`, já ignorado pelo git) e a põe no ambiente do processo antes de criar o cliente; a variável definida vence o arquivo. Leitor próprio, sem dependência; o valor nunca é impresso, registrado nem gravado |

`check` continua sem exigir credencial nem modelo.

### 5.3 Entrada do `event` (`ingestion/text.py`) — RF-01

- `text`: UTF-8 estrito (byte inválido é erro, código 1); BOM inicial removido.
- Normalização (D-E2-2): `\r\n` e `\r` viram `\n`; depois NFC. O texto normalizado é o gravado em
  `events.text` e o usado na extração e na conferência.
- Recusas antes de qualquer chamada: texto vazio ou só espaços; mais de 200.000 caracteres
  (D-E2-9); substituto isolado.
- `occurred_at` (opcional): ISO 8601 aceito por `datetime.fromisoformat`, gravado como veio
  (metadado, D10). `source` (opcional): texto de uma linha, até 200 caracteres. *M2.4:* a CLI valida tudo isso antes de criar o cliente e de abrir o `Store`, com `prepare_event` (`ingestion/ingest.py`, devolve `PreparedEvent`): entrada inválida é código 1 sem criar pasta de dados nem `memory.db`.
- `received_at`: hora UTC da gravação, `YYYY-MM-DDTHH:MM:SSZ`. *M2.2:* `normalize_event_text` aceita `bytes` ou `str` (BOM inicial removido nos dois); `source` também recusa substituto isolado; `validate_received_at` exige o formato exato e `received_at_now` o produz; erros são `IngestionError(ValueError)`, sem o texto.

### 5.4 Cliente LLM (`llm.py`)

```python
class LLMClient(Protocol):
    def complete_json(self, *, system: str, messages: list[dict], schema: dict) -> LLMReply: ...


@dataclass(frozen=True)
class LLMReply:
    data: dict  # JSON já validado contra o schema
    input_tokens: int
    output_tokens: int
```

- `AnthropicClient(model)`: `anthropic.Anthropic()` sem chave explícita; `messages.create` com
  `output_config={"format": {"type": "json_schema", "schema": …}, "effort": "low"}` (*M2.1:* achado 10),
  `max_tokens` 16.000, `max_retries` 2 do SDK (sem laço próprio de repetição para erro de rede ou
  429).
- `stop_reason` diferente de `end_turn` (`max_tokens`, `refusal`) é `LLMError` com o motivo; o
  Haiku 5.5 não tem *fallback* do servidor.
- Erros do SDK viram `LLMError` com mensagem curta por classe (`AuthenticationError` → “no valid
  Anthropic credentials: set ANTHROPIC_API_KEY or run ant auth login”, `RateLimitError`,
  `APIStatusError`, `APIConnectionError`), sem cabeçalhos nem corpo da requisição.
  *M2.4:* sem credencial nenhuma o SDK levanta `TypeError` (“Could not resolve authentication method…”) ao **enviar** o pedido, não ao criar o cliente; `AnthropicClient` converte só esse caso em `LLMError` com a mesma mensagem de credencial (qualquer outro `TypeError` sobe).
- `FakeClient(replies)`: devolve respostas roteirizadas em ordem, registra as chamadas recebidas e
  falha se chamado além do roteiro.

### 5.5 Extração e conferência (`ingestion/extract.py`, `verify.py`) — RF-02 a RF-04

Saída estruturada pedida ao LLM:

```json
{"memories": [{"title": "Ana moved to Santos.", "excerpts": ["decidiu se mudar para Santos"]}]}
```

- *Prompt* de sistema em inglês: `title` em inglês, frase simples sujeito-verbo-objeto que se
  sustenta sozinha (D1, D14); `excerpts` copiados literalmente do `event`, no idioma dele
  (RNF-07); de 1 a N `memory`. *M2.1:* texto final (achados 11 e 12):

```text
You extract long-term memories from the text of an event (a conversation, a note, a message).

Return every fact about people, places, things or decisions that is worth remembering later, one memory per fact. Ignore small talk and facts with no lasting value. If nothing is worth remembering, still return the single most useful fact.

For each memory:
- "title": one simple sentence, always in English even when the text is in another language, with subject, verb and object that stands on its own: use names, never pronouns or "the speaker" (when the author writes in the first person and is not named, write "The user"); no dates unless they are the fact itself. Example: "Ana lives in Santos."
- "excerpts": the pieces of the event text that justify the title. Copy each piece EXACTLY as it appears in the text, character by character, in the language of the text: same spelling, typos, accents, punctuation, quotes, spaces and line breaks. Do not translate, fix, summarize or join pieces; each excerpt must be one contiguous span of the text. Prefer short spans (a clause or a sentence).
```

Mensagem do usuário: `<event>\n{texto normalizado}\n</event>`. Nova tentativa (mesma conversa, com a resposta anterior como `assistant`): `Some excerpts are not exact copies of the event text:\n` + uma linha por `memory` recusada (`memory 2: excerpts 1, 3 are not exact copies` ou `memory 2: no excerpts`) + `\nReturn all memories again in the same order, copying those excerpts exactly from the event text (or choosing other spans that are exact copies).` *M2.1:* o pedido devolve todas as `memory` de novo (mais simples de juntar que só as corrigidas); a conferência roda sobre a lista nova inteira.

- Conferência de cada `memory` (código, não LLM): `title` passa por `normalize_title` e tem até
  300 caracteres; lista de `excerpts` não vazia; cada `excerpt` não vazio, em NFC, substring exata
  do texto normalizado. `excerpts` repetidos na mesma `memory` são reduzidos a um. *M2.2:* `verify_memories(texto, [(title, excerpts)])` devolve `Verification(memories, refusals)`; cada `Refusal` traz `position`, `title_error`, `no_excerpts` e `bad_excerpts` (índices a partir de 1, de `excerpt` vazio ou não literal), para a M2.3 montar a mensagem; a `memory` recusada fica fora da união de `title`s iguais.
- Novas tentativas (D-E2-5 (D20)): se alguma `memory` falha, uma nova mensagem na mesma conversa
  lista, por posição, as `memory` e os `excerpts` recusados e pede só a correção delas; no máximo
  2 novas tentativas por `event`. Depois, a `memory` que continua falhando é descartada e contada
  no aviso (`discarded 1 memory: excerpts not literal after 2 retries`). *M2.3:* toda `memory` recusada entra na nova tentativa; a recusada só pelo `title` (`Refusal.title_error`) ganha a linha `memory N: invalid title`; as outras formas seguem a regra acima. A resposta anterior entra como `{"role": "assistant", "content": <o JSON devolvido, como texto>}` (o `LLMClient` não expõe blocos do SDK). `extract` devolve `ExtractionResult(memories, discarded, discard_reasons, calls, input_tokens, output_tokens)`; os motivos (`invalid title`, `no excerpts`, `excerpts not literal`) vêm da primeira regra violada de cada `memory` descartada.
- `title`s iguais dentro do mesmo `event`: uma `memory` só, com a união dos `excerpts`.
- Nenhuma `memory` válida: nada é gravado (D-E2-1), código de saída 4. *M2.3:* `ingest` levanta `NoValidMemoryError` (subclasse de `IngestionError`, com `discarded`, `reasons` e os *tokens* gastos); a CLI da M2.4 a mapeia no código 4, antes dos demais `IngestionError`. `IngestResult` traz `event_id`, `memory_ids`, `title_warnings` (`TitleWarning(position, existing_ids)`, conferidos antes da gravação), descartes, chamadas e *tokens*. A chave do `.env` é copiada por `config.load_api_key_from_dotenv(repo_root, environ)`, chamada pelo `ingest` da CLI; `config.load` não a toca.

### 5.6 Gravação (`storage/db.py`) — RF-01, RF-03, RF-05

`Database.add_event_with_heads(text, occurred_at, source, received_at, memories, hook=None)`
grava, numa transação: o `event`, e para cada `(title, excerpts)` o `id` em `memory_ids`, a linha
de `heads` (`consolidated = 0`) e o `trigger` (`event_id`, `memory_id`, `excerpts`). Recusa antes
de abrir a transação: lista de `memory` vazia, `excerpts` vazio, `excerpt` vazio ou que não é
substring de `text`, `title` inválido. `hook("before_commit")` para o ensaio de falha: uma exceção
ali não deixa `event`, `id`, `head` nem `trigger`. Devolve `(event_id, [memory_id, …])`. Exposta em
`Store`. `add_event` e `create_head` continuam (usados pela E1 e pela E3). *M2.2:* a gravação compara o `excerpt` com o `text` sem normalizar (a NFC é da conferência); as recusas citam a posição da `memory` (`memory 2 has no excerpts`), nunca o texto.

### 5.7 `check` — `event_without_trigger`

Novo `code`, o 9.º, depois de `orphan_trigger`: `event` que não aparece em `triggers`. `detail`:
`id` do `event`. Somente leitura, como os demais.

### 5.8 CLI (`cli.py`) — RF-27

```
llm-memory ingest FILE [--source TEXT] [--occurred-at ISO8601]
```

- `FILE` é um caminho ou `-` (entrada padrão, lida como bytes e decodificada em UTF-8).
- Saída em `stdout`: `ingested event <id>: memories <id>, <id>`; avisos em `stderr`, um por
  linha: `memory <id> has the same title as head(s) <id>, …`, `discarded <n> memory/memories: …`.
- Códigos: 0 gravado; 1 configuração, entrada inválida ou erro do LLM (`LLMError`); 4 nenhuma
  `memory` válida (nada gravado). O 2 continua para “not implemented” (`consolidate`, `serve`).
- Ajuda do `ingest` sem “(not implemented)”; esqueletos: “not implemented (E3–E4)”.

### 5.9 Dependências

- `anthropic` (SDK oficial, D16), versão mínima a da instalação na M2.2, travada em `uv.lock`
  (D-E2-3). Nenhuma outra dependência de execução.

### 5.10 Segurança e robustez

- A credencial nunca é lida, impressa nem gravada pelo projeto; testes conferem que nenhuma
  mensagem de erro contém o valor de uma chave falsa definida no ambiente.
- Testes da `ingestion` e da CLI rodam com a rede bloqueada (`socket` substituído numa *fixture*)
  e com o `FakeClient`; um teste prova que o `AnthropicClient` não é construído quando o cliente é
  injetado.
- Nenhum texto de `event`, `excerpt` ou `title` em mensagem de erro ou aviso (princípio 5).

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| RF-01 `event` guardado completo (`text`, `occurred_at`, `source`, `received_at`) | §5.3, §5.6 | M2.2, M2.4 |
| RF-02 de 1 a N `memory`, `title` em inglês (D1, D14) | §5.5 | M2.3 |
| RF-03 `trigger` = `excerpts` literais escolhidos pelo LLM (D2) | §5.5, §5.6 | M2.2, M2.3 |
| RF-04 conferência literal e nova seleção até o limite de D20 | §5.5 | M2.2, M2.3 |
| RF-05 `head` `pending` | §5.6 | M2.2 |
| RF-06 `title` repetido achado por `ids_for_title` (D-E1-17) | §5.8 | M2.4 |
| RF-07 consolidação na `ingestion` | Fora (D-E2-6) | E3 |
| RF-27 `ingest` na CLI | §5.8 | M2.4 |
| RNF-02 sem custo em teste | §5.4, §5.10 | M2.3, M2.4 |
| RNF-03 segredos | §5.2, §5.10 | M2.3, M2.5 |
| RNF-07 idioma | §5.5 | M2.1, M2.3 |
| R6 o LLM parafraseia | §5.5, achados da M2.1 | M2.1, M2.3, M2.5 |
| Critério de saída E2: `event`s de teste viram `pending` com `excerpts` conferidos; ensaio real dentro do orçamento (D19) | §5.5, §5.6 | M2.4, M2.5 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone
intermediário (nem a M2.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta,
é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um
milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram
registradas no WORKLOG/commit.

### M2.1 — Reconhecimento (extração real com o Haiku 5.5)

Objetivo: medir com a API, dentro do orçamento de D-E2-4 (D19), o que a §2.2 não mede: quantos
`excerpts` vêm literais na primeira resposta, quantos se corrigem com 1 e 2 novas tentativas,
quantas `memory` por `event`, qualidade dos `title`s, *tokens*, custo e tempo por `event`, e o
`effort` a usar. Nenhum código de produção; scripts descartáveis em `<rascunho>/e2/`; `event`s
sintéticos escritos para o ensaio (nenhum dado pessoal real). A aprovação da M2.1 é a aprovação
deste PRD: o código de produção da etapa começa depois dela (Portão do SKILL.md;
`verificar_portao.py`).

- [x] **M2.1 aprovado** (13/12/2026)

**Submilestones**

- [x] **M2.1.1** — Conjunto de 20 `event`s sintéticos (português e inglês; curtos e longos; um fato e vários; com `\r\n`, NFD, aspas tipográficas, listas e diálogo) em `<rascunho>/e2/eventos/` *`gerar_eventos.py`; também espaços repetidos, tabulação, erros de digitação, emoji, `event` irrelevante, texto de 29 parágrafos*
- [x] **M2.1.2** — Script de medição com o *prompt* e o JSON Schema da §5.5, rodado com `effort` `low` e `medium`: taxa de `excerpts` literais na 1.ª resposta e após 1 e 2 novas tentativas, `memory` por `event`, *tokens*, custo e tempo por `event` *achados 9 e 10*
- [x] **M2.1.3** — Leitura dos `title`s: proporção que é frase sujeito-verbo-objeto em inglês e se sustenta sozinha; casos de paráfrase anotados (R6) *achados 11 a 13; nenhuma paráfrase*
- [x] **M2.1.4** — Ajustes registrados neste PRD (§2.3, §5.4 `effort`, §5.5 texto do *prompt*, decisões) *`effort` `low`; *prompt* final; nenhuma decisão alterada pelos números*

**Critérios de aprovação**

- [x] Gasto total da M2.1 registrado e dentro do orçamento de D-E2-4. *US$ 0,0076 de US$ 2*
- [x] Achados novos na §2.3, com números, e efeito em cada decisão afetada. *achados 9 a 13*
- [x] Nenhum dado real nem credencial dentro do repositório ou no `<rascunho>` além do necessário para rodar. *`event`s sintéticos; a chave fica só no `.env` (ignorado pelo git); os resultados `res_*.json` não a contêm*

### M2.2 — Texto, conferência literal e gravação conjunta

Objetivo: a base sem LLM: normalizar o `event`, conferir `excerpts` e gravar `event` + `head`s numa
transação.

- [x] **M2.2 aprovado** (13/12/2026, por critérios)

**Submilestones**

- [x] **M2.2.1** — `ingestion/text.py`: `normalize_event_text` e recusas da §5.3 (D-E2-2, D-E2-9) *`tests/ingestion/test_text.py`, 53 testes; módulo a 100%*
- [x] **M2.2.2** — `ingestion/verify.py`: conferência literal da §5.5 (sem LLM) *`tests/ingestion/test_verify.py`, 25 testes; módulo a 100%*
- [x] **M2.2.3** — `Database.add_event_with_heads` e `Store.add_event_with_heads` (§5.6, D-E2-1) *`tests/storage/test_db.py`, 20 testes da operação (10 recusas); `test_store.py` e `test_ensaio_falha.py`, 1 cada*
- [x] **M2.2.4** — `check`: `event_without_trigger` (§5.7) *`tests/storage/test_check.py`: `test_codes_are_the_nine_of_the_spec_in_order` e 4 testes do novo `code`*
- [x] **M2.2.5** — Dependência `anthropic` acrescentada ao `pyproject.toml` e ao `uv.lock` (D-E2-3); nenhum uso ainda *`anthropic>=2.20.0` (16 pacotes novos no `uv.lock`); nenhum `import` em `src/`*

**Critérios de aprovação**

- [x] Testes nomeados: `\r\n` e `\r` viram `\n`; NFD vira NFC; BOM removido; vazio, só espaços, acima do limite e substituto isolado recusados. *`test_text.py`: `test_crlf_and_cr_become_lf`, `test_nfd_becomes_nfc`, `test_bom_is_removed_from_bytes`, `test_empty_or_whitespace_only_text_is_refused`, `test_text_above_the_limit_is_refused_with_counts_and_no_text`, `test_a_lone_surrogate_is_refused_without_the_text`; 53 passam*
- [x] Testes nomeados: `excerpt` literal aceito; paráfrase, trecho vazio, lista vazia e trecho em NFD contra texto em NFC (depois da normalização, aceito) tratados como a §5.5 diz. *`test_verify.py`: `test_a_literal_excerpt_is_accepted`, `test_a_paraphrase_is_refused_by_index`, `test_an_empty_excerpt_is_refused_by_index`, `test_an_empty_excerpt_list_is_refused_as_no_excerpts`, `test_an_nfd_excerpt_against_an_nfc_text_is_accepted_after_the_normalization`; 25 passam*
- [x] Testes nomeados: gravação conjunta cria `event`, `head`s `pending` e `trigger`s; recusa antes da transação não grava nada; exceção em `before_commit` não deixa `event`, `id`, `head` nem `trigger`; `check` sem problemas depois de uma gravação conjunta e com `event_without_trigger` depois de um `add_event` isolado. *`test_db.py`: `test_add_event_with_heads_creates_the_event_the_pending_heads_and_the_triggers`, `..._refuses_before_the_transaction_and_writes_nothing` (10 casos), `..._undone_by_an_exception_in_before_commit_leaves_nothing`; `test_check.py`: `test_a_joint_write_leaves_no_problem_for_check`, `test_an_event_alone_after_add_event_is_reported_after_a_clean_state`*
- [x] Mutações (regras de integridade): sem a transação única (gravar o `event` antes), sem a recusa de `excerpts` vazio e sem a conferência de substring na gravação, um teste falha em cada caso. *`mutar_m2_2.py`: 18 de 18 mutações mortas; (a) pelo `..._undone_by_an_exception_in_before_commit_leaves_nothing`, (b) e (c) pelo `..._refuses_before_the_transaction_and_writes_nothing`*
- [x] Lint, formatação e suíte rápida limpos; cobertura ≥ 90%. *`ruff check` e `ruff format --check` limpos; 416 passaram, 8 `slow` fora (e passam à parte); cobertura total 100%*

### M2.3 — Cliente LLM e extração

Objetivo: o caminho do texto às `memory` conferidas, com o cliente falso nos testes.

- [x] **M2.3 aprovado** (13/12/2026, por critérios)

**Submilestones**

- [x] **M2.3.1** — `llm.py`: `LLMClient`, `LLMReply`, `LLMError`, `AnthropicClient` (§5.4) e `FakeClient` *`tests/test_llm.py`, 23 testes; módulo a 100%*
- [x] **M2.3.2** — `ingestion/extract.py`: *prompt* e JSON Schema fixados na M2.1, conferência, novas tentativas e descarte (§5.5, D-E2-5) *`tests/ingestion/test_extract.py`, 13 testes; módulo a 100%*
- [x] **M2.3.3** — `ingestion/ingest.py`: `ingest(store, client, text, source, occurred_at)` → `IngestResult` (ids, avisos de `title` repetido, descartes), sem gravar nada se nenhuma `memory` sobra *`tests/ingestion/test_ingest.py`, 14 testes; módulo a 100%*
- [x] **M2.3.4** — `config.py`: `LLM_MEMORY_EXTRACTION_MODEL` (§5.2, D-E2-8) e leitura de `ANTHROPIC_API_KEY` do `.env` quando a variável falta (§5.2, D-E2-3 variante) *`tests/test_config.py`, 24 testes novos (modelo e `.env`); módulo a 100%*

**Critérios de aprovação**

- [x] Testes nomeados com o `FakeClient`: resposta toda literal grava na 1.ª chamada; paráfrase corrigida na 1.ª e na 2.ª nova tentativa; paráfrase depois de 2 novas tentativas descarta só aquela `memory` (3 chamadas no total); todas descartadas não gravam nada; `title`s iguais no mesmo `event` viram uma `memory`; `title` igual a `head` existente gera o aviso com os `id`s. *`test_ingest.py`: `test_a_literal_reply_saves_the_event_and_its_memories`, `test_a_paraphrase_is_fixed_on_the_first_retry_and_saved`, `test_a_paraphrase_after_two_retries_saves_only_the_other_memory`, `test_all_memories_discarded_save_nothing`, `test_equal_titles_in_one_event_become_one_memory`, `test_a_title_equal_to_an_existing_head_warns_with_the_ids`; `test_extract.py`: `test_a_paraphrase_is_fixed_by_the_second_retry`; todos passam*
- [x] Testes nomeados do `AnthropicClient` com transporte falso (sem rede): parâmetros enviados (modelo, `output_config` com o schema e o `effort`), `refusal` e `max_tokens` viram `LLMError`, erros do SDK viram `LLMError` com a mensagem da §5.4, sem o valor da chave falsa. *`test_llm.py`: `test_request_carries_model_schema_and_effort`, `test_a_stop_reason_other_than_end_turn_is_an_llm_error` (2 casos), `test_sdk_status_errors_become_short_llm_errors_without_the_key` (4 casos), `test_a_connection_error_becomes_an_llm_error_without_the_key`; passam*
- [x] Rede bloqueada em `tests/ingestion/` e em `tests/test_llm.py`; nenhum teste chama a API (RNF-02). *fixture `block_network` em `tests/conftest.py` (autouse em `tests/ingestion/conftest.py`); `test_llm.py::test_the_network_is_blocked`; transporte falso `httpx2.MockTransport`*
- [x] Testes nomeados do `.env`: chave copiada quando a variável falta; variável definida vence o arquivo; `.env` ausente ou sem a linha não é erro; o valor não aparece em nenhuma mensagem nem saída. *`test_config.py`: `test_dotenv_key_is_copied_when_the_variable_is_missing`, `test_a_defined_variable_wins_over_the_dotenv`, `test_a_missing_dotenv_is_not_an_error`, `test_a_dotenv_without_the_line_is_not_an_error` (4 casos), `test_the_key_value_is_never_printed`, `test_an_unreadable_dotenv_is_a_config_error_without_content`; passam*
- [x] Mutação (regra de risco): sem o limite de 2 novas tentativas, o teste do descarte falha. *17/17 mortas; sem o limite, `test_a_paraphrase_after_two_retries_discards_only_that_memory` falha; `mutar_m2_3.py` no rascunho*
- [x] Lint, formatação e suíte rápida limpos; cobertura ≥ 90%. *489 passaram, 8 `slow` não selecionados; cobertura 100%*

### M2.4 — `ingest` na CLI e documentação

Objetivo: integrar ao fluxo principal.

- [x] **M2.4 aprovado** (13/12/2026, por critérios)

**Submilestones**

- [x] **M2.4.1** — `llm-memory ingest` real (§5.8): arquivo ou `-`, `--source`, `--occurred-at`, saída e códigos 0, 1 e 4 *`cli.py`: `run_ingest` e `main(argv, *, client_factory, repo_root)`; `prepare_event` antes do `Store`; `tests/test_cli_ingest.py`, 27 testes (1 `slow`)*
- [x] **M2.4.2** — Esqueletos com “not implemented (E3–E4)”; ajuda do `ingest` atualizada *`consolidate` e `serve` dizem “(E3–E4)”; `test_ingest_help_no_longer_says_not_implemented`, `test_skeleton_*` em `test_cli.py`*
- [x] **M2.4.3** — ***Removido pelo responsável em 13/12/2026*** *(`README.md` apagado e fora do planejamento; `readme` saiu do `pyproject.toml`).* ~~`README.md`: credencial (`ANTHROPIC_API_KEY` ou `ant auth login`), `LLM_MEMORY_EXTRACTION_MODEL`, comando `ingest` com exemplos, códigos de saída, `event_without_trigger` no que fazer com cada `code`, custo estimado por `event` *`README.md`: seção `ingest` (credencial, modelo, exemplos, códigos, custo ≈ US$ 0,00015), variáveis de ambiente; `event_without_trigger` já estava na tabela do `check`*~~

**Critérios de aprovação**

- [x] Testes nomeados da CLI com o `FakeClient` injetado e a rede bloqueada: código 0 com a linha de saída; 4 sem nada gravado; 1 para arquivo ausente, UTF-8 inválido, `--occurred-at` inválido, configuração inválida e `LLMError`; entrada pela entrada padrão; saída em UTF-8 com redirecionamento. *`test_cli_ingest.py`: `test_ingest_saves_and_prints_the_event_and_memory_ids`, `…without_a_valid_memory_returns_4_and_saves_nothing`, `…missing_file…`, `…invalid_utf8_in_the_file…`, `…invalid_occurred_at…`, `…invalid_configuration…`, `…llm_error…`, `test_invalid_input_returns_1_and_creates_neither_folder_nor_database` (4 casos), `…reads_standard_input_as_bytes`, `…output_is_utf8_when_redirected` (`slow`); passam*
- [x] `event`s de teste (os 20 da M2.1, com respostas roteirizadas) viram `head`s `pending` com `excerpts` conferidos, e `check` sem problemas depois (critério de saída da E2). *`test_the_twenty_m21_events_become_pending_heads_and_check_is_clean` com `tests/ingestion/data/events_m21.json` (19 KB); passa*
- [x] Lint, formatação e suíte rápida limpos; cobertura ≥ 90%. *limpos; 514 passaram, 9 `slow` não selecionados; cobertura 100%*

### M2.5 — Ensaio real e encerramento

Objetivo: rodar o `ingest` real com o Haiku 5.5 dentro do orçamento e fechar a etapa.

- [x] **M2.5 aprovado** (13/12/2026) *entregue em 13/12/2026; aguarda a aprovação do responsável (ver §2.4)*

**Submilestones**

- [x] **M2.5.1** — `llm-memory ingest` real sobre os 20 `event`s da M2.1 numa pasta de dados temporária: `memory` gravadas, descartes, novas tentativas, *tokens*, custo e tempo *CLI: 20 de 20 com código 0, 59 `memory`, `stderr` vazio, 5,1 a 7,5 s por `event` (113 s no total, com a partida do `uv`); biblioteca (`ingest()`, mesma lista): 59 `memory`, 0 descartes, 21 chamadas (1 nova tentativa, no `event` 6), 16.850 *tokens* de entrada e 3.406 de saída, US$ 0,0034, 1,1 a 4,0 s por `event`*
- [x] **M2.5.2** — `check` sem problemas na pasta do ensaio *`llm-memory check` nas duas pastas: “no problems found”, código 0*
- [x] **M2.5.3** — Suíte inteira (com os lentos) no Windows, em Python 3.13 e 3.12; busca da credencial real (sem exibi-la) em logs, banco, pasta de dados e `git log --all -p` *523 passaram em 3.13 (35 s) e em 3.12 (70 s), cobertura 100%; credencial: 0 ocorrências em `src/`, `tests/`, `README.md`, `docs/`, `WORKLOG.md`, nos dois `memory.db`, nas saídas do ensaio e nos 2.061.321 bytes de `git log --all -p`*

**Critérios de aprovação**

- [x] Gasto do ensaio registrado e, somado ao da M2.1, dentro do orçamento de D-E2-4. *US$ 0,0034 (biblioteca, medido) + ≈ US$ 0,0034 (CLI, estimado pelo mesmo custo médio) + US$ 0,0076 (M2.1) ≈ US$ 0,0144 de US$ 2,00 (0,7%)*
- [x] Todo `excerpt` gravado é substring do `event` (consulta na pasta do ensaio); taxa de descarte registrada. *consulta somente leitura nas duas pastas: 59 de 59 `excerpts` literais, 0 `event` sem `trigger`, 0 `head` com `consolidated` ≠ 0; descartes: 0 de 59 propostas na biblioteca (0%)*
- [x] 0 ocorrências da credencial real em log, banco, relatório ou histórico git. *contagens por script que lê o valor do `.env` em memória: 0 em todos os alvos; `git check-ignore .env` o ignora e `git log --all -- .env` é vazio*
- [x] Checklist da §8 completo e assinado pelo responsável. *assinado pelo responsável em 13/12/2026*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M2.1 Reconhecimento | E1; D-E2-4 decidida e credencial configurada | 0,5 d |
| M2.2 Texto, conferência e gravação | M2.1; D-E2-1, D-E2-2, D-E2-3, D-E2-9 | 0,75 d |
| M2.3 Cliente LLM e extração | M2.2; D-E2-5, D-E2-8 | 0,75 d |
| M2.4 CLI e documentação | M2.3; D-E2-7 | 0,5 d |
| M2.5 Ensaio real e encerramento | M2.4; D-E2-4 | 0,5 d |
| **Total** | | **≈ 3 dias úteis** (o PRD mãe estimava 3 d) |

## 8. Definition of Done da E2

- [x] Todos os critérios de M2.1–M2.5 marcados, com evidência. *M2.1 a M2.5 aprovados (M2.2 a M2.4 por critérios)*
- [x] Um `event` vira `head`s `pending` com `excerpts` literais, gravados numa transação; nenhum `event` sem `trigger`. *ensaio real: 20 `event`s viram 59 `head`s `pending` com 59 `excerpts` literais, 0 `event` sem `trigger`, `check` limpo*
- [x] Nenhuma chamada real à API na suíte; gasto real total dentro do orçamento de D-E2-4. *523 testes passam com a rede bloqueada; gasto total ≈ US$ 0,0144 de US$ 2,00*
- [x] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git. *0 ocorrências em todos os alvos da M2.5.3; `.env` ignorado e fora do histórico*
- [ ] ~~README suficiente para iniciar a E5a sem contexto adicional.~~ ***Removido pelo responsável em 13/12/2026:*** *o projeto não tem README (“eu removi readme.md. remova do planejamento, não é para implementar readme”); a documentação fica nos PRDs e no WORKLOG*
- [x] Merge e tag realizados; PRD mãe atualizado. *merge `--no-ff` em `feat/memoria-llm` e tag `e2-ingestion` (commits na entrada de encerramento do WORKLOG); PRD mãe v1.14*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E2-1 | Como gravar um `event` e suas `memory` sem que uma queda (ou a recusa de todas as `memory`) deixe `event` sem `trigger` (achado 2)? | M2.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: chamar o LLM e conferir tudo antes de gravar; depois, uma operação nova `add_event_with_heads` grava `event`, `head`s e `trigger`s numa transação (§5.6); `code` `event_without_trigger` no `check` para vigiar a regra (§5.7). Sem mudança de esquema. Alternativa: `add_event` e `create_head` separados (como hoje) e aceitar `event` sem `memory` como estado válido — mais simples, mas deixa um estado que nada consolida e que o `check` não vê |
| D-E2-2 | Como comparar `excerpts` com um `event` que chega com `\r\n` ou em NFD (achados 4 e 5)? | M2.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: normalizar o `event` antes de gravar (`\r\n` e `\r` → `\n`, depois NFC) e comparar o `excerpt` em NFC com o texto normalizado. O `event` gravado difere do original só no fim de linha e na forma Unicode (mesmo texto visível); anotar em RF-01. Alternativa: gravar o original e comparar numa cópia normalizada — os `excerpts` deixariam de ser substrings do texto gravado |
| D-E2-3 | Como chamar a API (achado 6)? | M2.2 | **Decidido em 13/12/2026 com a variante do responsável:** a credencial fica no `.env` da raiz do repositório (já ignorado pelo git); o `ingest` a copia para o ambiente quando `ANTHROPIC_API_KEY` não está definida (§5.2). **Proposta**: SDK oficial `anthropic` (D16) como única dependência de execução, travado em `uv.lock`; saída estruturada por JSON Schema (`output_config.format`); credencial resolvida pelo SDK (`ANTHROPIC_API_KEY` ou perfil do `ant`), nunca lida pelo projeto. Custo: 16 pacotes, 31 MB. Alternativa: HTTP com `urllib` da biblioteca padrão — sem dependência, mas repetição, erros tipados e validação ficariam por nossa conta |
| D-E2-4 (D19) | Qual o orçamento de custo real de API para a E2? | M2.1 | **Decidido em 13/12/2026 com a variante do responsável: US$ 2** para a E2 inteira (M2.1 gastou US$ 0,0076, achado 10). **Proposta**: **US$ 5** para a E2 inteira (M2.1 + ensaio da M2.5), com o gasto somado a cada rodada a partir de `usage` e a rodada interrompida ao chegar no limite. Estimativa (achado 7): ≈ US$ 0,001 por `event`; os 20 `event`s × 2 `effort`s × até 3 chamadas ficam abaixo de US$ 0,50. Precisa da credencial configurada pelo responsável (achado 8) |
| D-E2-5 (D20) | Quantas novas tentativas quando um `excerpt` não é literal, e o que fazer depois? | M2.3 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: até **2** novas tentativas por `event`, na mesma conversa, pedindo só a correção das `memory` recusadas (§5.5); depois, a `memory` é descartada e contada no aviso, sem texto; as demais são gravadas. Nenhuma válida: nada gravado, código 4. Revisar o número com a taxa medida na M2.1 |
| D-E2-6 | RF-07 (modificação explícita dispara a `consolidation` na `ingestion`) entra na E2? | Aprovação do PRD | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: não. Sem a `consolidation` (E3) não há o que disparar; a E3 decide como detectar e chamar a partir do `ingest`. A E2 deixa o ponto de extensão: `ingest` devolve os `id`s criados |
| D-E2-7 | Formato do `ingest` na CLI? | M2.4 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: `llm-memory ingest FILE` (ou `-`) `[--source] [--occurred-at]`, uma linha em `stdout` (`ingested event 12: memories 31, 32`), avisos em `stderr`, códigos 0, 1 e 4 (§5.8). Alternativa: saída JSON — útil para máquinas, mas o consumidor por máquina é o MCP da E4 |
| D-E2-8 | Como escolher o modelo da extração (D18)? | M2.3 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: variável opcional `LLM_MEMORY_EXTRACTION_MODEL`, padrão `claude-haiku-5-5`; `effort` fixo no código com o valor medido na M2.1 (sem variável para ele) |
| D-E2-9 | Limite de tamanho do `event`? | M2.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: 200.000 caracteres (≈ 50 mil *tokens*), recusado antes da chamada; mantém o pedido abaixo dos 100 mil *tokens* em que o preço do Haiku 5.5 dobra (achado 7). Texto maior: o operador divide |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| O Haiku 5.5 parafraseia muito e descarta `memory` demais (R6) | Taxa medida na M2.1; *prompt* ajustado; D-E2-5 revisada com o número; trocar o modelo é só a variável de D-E2-8 |
| `title`s fracos (não sustentam sozinhos) prejudicam a `consolidation` | Leitura na M2.1.3; *prompt* com exemplos; a qualidade real se mede na E5a |
| Gasto acima do orçamento | Soma por rodada e parada no limite (D-E2-4); suíte sem API (RNF-02) |
| Credencial vazar em mensagem de erro do SDK | Mensagens próprias por classe de erro (§5.4); teste com chave falsa; busca da credencial real na M2.5 |
| O SDK `anthropic` mudar de versão maior | Versão travada em `uv.lock`; o `LLMClient` isola o resto do código do SDK |
| A normalização do `event` (D-E2-2) ser vista como perda do original | Só fim de linha e forma Unicode mudam; anotado em RF-01; o responsável decide em D-E2-2 |
