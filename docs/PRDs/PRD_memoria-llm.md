# PRD — memoria-llm: memória de longo prazo para agentes LLM

| Campo | Valor |
|---|---|
| Versão | 1.81 |
| Data | 18/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| Status | **Aprovado** em 11/12/2026 pelo responsável; E0, E1, E2, E5a, E3, E4 e E5b concluídas (12 a 14/12/2026); **E6 concluída** (14/12/2026): leitura no modelo de *skill*, extração com valores no `title`, juiz Sonnet e distratores; meta do O1 (D-E6-9) não atingida na parte (b), `agent` 9 × `flat_dated` 10, desvio aceito. **E7 concluída** (14/12/2026): *harness* com conferência antes de responder (`llm-memory ask`); meta de D-E7-6 atingida. **E8 concluída** (15/12/2026): síntese telegráfica de cada `trigger` no `list_heads`, paráfrase marcada; em 15 perguntas inéditas, `agent_checked` 15 × `agent_plain` 14, 0 pioras; desvio aceito na meta (a) e (b) das 8 perguntas da M8.10. **E9 concluída** (15/12/2026): busca no lugar da lista inteira de `head`s; no `longmemeval_m` (170 sessões, ≈ 600 mil *tokens*), `agent_checked` 3 de 3 contra `compacted` 2 e `raw_truncated` 0; custo da `consolidation` limitado; desvio aceito na meta (b). **E10: M10.5 aprovada por critérios** (16/12/2026): uso local, com a memória global ligada ao Claude Code sem mudar a arquitetura testada; conversor, gravação, subagente `memoria`, skill e pacote do plugin prontos; falta o uso real. **E11 concluída** (18/12/2026): RAG híbrido do notebook (BM25 + *embeddings* + RRF 2:1, sem *rerank*, *chunking* por rodada) como condição de comparação no `longmemeval_m` (170 sessões, `consolidation` em Haiku); nas 43 perguntas inéditas, memória (`agent_checked`) 39 × `rag` 33 (6 pares discordantes, todos a favor da memória, p = 0,031) e `flat_dated` 32; o `rag` custa ≈ 7 vezes menos por acerto com a construção da memória; rodada em Sonnet não feita. **D18 alterada** (18/12/2026): `consolidation` em Haiku por padrão. Detalhes por etapa em §13.4 |
| Repositório | Local, `gestao-projetos/memoria-llm`, sem remoto — branch de trabalho `feat/memoria-llm` |
| Escopo de código | `src/llm_memory/`, `tests/` |

**Histórico:** v0.1 diagnóstico, arquitetura e plano por macroetapas (a partir da sessão de desenho de 09 a 11/12/2026) · v0.2 decisão do responsável: D18 (Haiku na extração, Sonnet na `consolidation`) · v0.3 decisões do responsável: D23 (testes locais, sem remoto) e D24 (`uv`, `ruff`, `pytest`, Python 3.12+) · v1.0 aprovado pelo responsável em 11/12/2026 · v1.1 E0: PRD em rascunho · v1.2 E0: M0.1 entregue (PRD v0.3) · v1.3 E0: PRD v1.0 e M0.1 aprovados · v1.4 E0: M0.2 aprovada por critérios · v1.5 E0: M0.3 aprovada por critérios (D-E0-7: CLI em inglês) · v1.6 E0 concluída (merge `24d03c4`, tag `e0-fundacao`); desvios em §13.4 · v1.7 E1: PRD em rascunho (propõe alterar §12.2 e §12.3 por D-E1-1; ainda não aplicado a este documento) · v1.8 E1: PRD v0.2 revisado (propõe também alterar §9.3 e §10.2 por D-E1-9 e D-E1-10; ainda não aplicado) · v1.9 E1: PRD v1.0 e M1.1 aprovados; D-E1-1 a D-E1-10 decididas; desvios da E1 em §13.4 · v1.10 E1: `head`s no SQLite (D-E1-16 a D-E1-19); D8, D9 e D13 alteradas; sem `rename` e sem consolidação na leitura; E5a (medição antecipada) entre E2 e E3; E5 vira E5b · v1.11 E1 concluída (merge `0fd42a0`, tag `e1-armazenamento`); desvios em §13.4 · v1.12 E2: PRD em rascunho (assume D19 e D20 como D-E2-4 e D-E2-5; propõe RF-07 na E3, D-E2-6) · v1.13 E2: PRD v1.0 e M2.1 aprovados; D19 (US$ 2 na E2) e D20 (2 novas tentativas) decididas; RF-07 vai para a E3 · v1.14 E2 concluída (merge `de27679`, tag `e2-ingestion`); desvios em §13.4; projeto sem README · v1.15 E5a: PRD em rascunho (assume D19 como D-E5a-1, proposta US$ 5; LongMemEval *knowledge update* do *oracle cleaned*, 78 perguntas) · v1.16 E5a: PRD v0.2 reduzido a pedido do responsável (20 perguntas, 2 condições, 6 chamadas por pergunta; D-E5a-1 proposta US$ 1) · v1.17 E5a: PRD v0.2 aprovado; D19 decidida para a E5a (D-E5a-1: US$ 1); M5a.1 entregue (piloto em 5 perguntas, US$ 0,144) · v1.18 E5a: PRD v1.0 e M5a.1 aprovados · v1.19 E5a: M5a.2 aprovada por critérios · v1.20 E5a: M5a.3 aprovada por critérios (`llm-memory eval`) · v1.21 E5a concluída (merge `6f83bc5`, tag `e5a-medicao-antecipada`); decisão: seguir para a E3; lições e desvios em §13.4 · v1.22 E3: PRD em rascunho (assume D19 como D-E3-1, D21 como D-E3-7 e RF-07 como D-E3-6; propõe tabela `decisions` e esquema v2) · v1.23 E3: PRD v0.2 aprovado; D19 decidida para a E3 (D-E3-1: US$ 1), D21 decidida (D-E3-7: comando `consolidate`, sem agendador), RF-07 (D-E3-6: `ingest` consolida sempre); esquema v2 sem migração (D-E3-3) · v1.24 E3: M3.1 entregue (piloto em 2 rodadas, US$ 0,1465); D-E3-10 proposta (`supersede` restrito) · v1.25 E3: 3.ª rodada da M3.1 (US$ 0,2218 no total); D-E3-10 retirada, D-E3-5 mantida · v1.26 E3: M3.1 aprovada pelo responsável · v1.27 E3: M3.2 aprovada por critérios (esquema v2, `decisions`) · v1.28 E3: M3.3 aprovada por critérios (passos 1–3 e `consolidate_pending`) · v1.29 E3: M3.4 aprovada por critérios (`consolidate`, `ingest` e `eval`) · v1.30 E3 concluída (merge `e503c4f`, tag `e3-consolidation`); lições e desvios em §13.4 · v1.31 E4: PRD em rascunho (assume D17 como D-E4-3, D19 como D-E4-2, D21 como D-E4-5 e D25 como D-E4-4; propõe o SDK `mcp` 2.x, D-E4-1) · v1.32 E4: PRD v1.0 e M4.1 aprovados; D-E4-1 a D-E4-5 decididas (SDK `mcp` 2.x; US$ 0,25; D17 sem filtro na E4, para a E5b; D25 e `merged` fora de alcance; D21 sem consolidar ao iniciar o `serve`) · v1.33 E4 concluída (merge `c777cdc`, tag `e4-leitura-mcp`); lições e desvios em §13.4 · v1.34 E5b: PRD em rascunho (assume D19 como D-E5b-1, D22 como D-E5b-5, D17 como D-E5b-6 e D25 como D-E5b-7; propõe as 58 perguntas reservadas, as condições `agent` e `flat_dated` e US$ 1,60) · v1.36 E5b: PRD v0.2 reduzido a pedido do responsável (≈ 300 chamadas: piloto em 5 perguntas e ensaio em 26 das reservadas, três condições mantidas; D-E5b-1 proposta US$ 0,80) · v1.37 E5b: PRD v0.2 aprovado; D19 decidida para a E5b (D-E5b-1: US$ 0,80), D22 (D-E5b-5: meta fixada antes do ensaio), D17 (D-E5b-6: sem filtro) e D25 (D-E5b-7: sem ferramenta) · v1.38 E5b: M5b.1 entregue (piloto em 5 perguntas, US$ 0,1494); D-E5b-9 proposta · v1.39 E5b: PRD v1.0 e M5b.1 aprovados; D19 alterada para a E5b (D-E5b-1: US$ 0,85, ensaio com 26 perguntas) · v1.40 E5b: M5b.2 aprovada por critérios (chamada com ferramentas e agente) · v1.41 E5b: M5b.3 aprovada por critérios (conjunto, `flat_dated`, juiz novo, relatório) · v1.42 E5b concluída (merge `6725eae`, tag `e5b-avaliacao`); resultado, lições e desvios em §13.4; D17, D22 e D25 fechadas · v1.43 E6: PRD em rascunho (macroetapa nova depois da E5b: leitura no modelo de *skill*, extração com valores no `title`, juiz Sonnet e distratores) e, no mesmo dia, PRD v1.0 e M6.1 aprovados; D-E6-1 a D-E6-10 decididas (D19: M6.1 US$ 0,7603 aceito e US$ 0,90 no ensaio; D22: meta em D-E6-9; D6 e O3 alterados por D-E6-2, texto reescrito no encerramento) · v1.44 E6 concluída (merge e tag `e6-leitura-extracao`); O3, D6, RF-22 a RF-24 e §11 reescritos (D-E6-2); resultado, lições e desvios em §13.4 · v1.45 E7: PRD em rascunho (memória integrada ao *harness* do agente, com conferência obrigatória antes de responder; assume D19 como D-E7-1 e D22 como D-E7-6; propõe O3, RF-27 e requisito do *harness* no encerramento) · v1.46 E7: PRD v1.0 aprovado; D-E7-1 a D-E7-9 decididas (D19: US$ 1,00; D22: meta em D-E7-6); implementação suspensa pelo responsável · v1.47 E7: implementação retomada pelo responsável; M7.1 aprovada (5 perguntas de valor anterior confirmadas) · v1.48 E7: M7.2 a M7.4 aprovadas por critérios; M7.5 entregue (meta de D-E7-6 atingida, US$ 0,83); O3, RF-27 e RF-29 (*harness*) atualizados; resultado e lições em §13.4 · v1.49 E7 concluída (merge `0ff544c`, tag `e7-harness-conferencia`) · v1.50 E8: PRD em rascunho (síntese telegráfica do `trigger` no `list_heads`, a partir de dois testes descartáveis; assume D19 como D-E8-1 e D22 como D-E8-8) · v1.51 E8: PRD v1.0 aprovado; D-E8-1 a D-E8-9 decididas (D19: US$ 1,40, teto 1,35; D22: meta em D-E8-8) · v1.52 E8: M8.1 aprovada; D-E8-10 decidida (formato telegráfico só no *prompt*; paráfrase conferida por código) · v1.53 E8: M8.2 aprovada por critérios (esquema v3) · v1.54 E8: M8.3 aprovada por critérios (extração com `description` conferida) · v1.55 E8: M8.4 aprovada por critérios (síntese no `list_heads`) · v1.56 E8: M8.5 aprovada por critérios (`agent_plain` e meta de D-E8-8) · v1.57 E8 concluída (M8.6 a M8.11; D-E8-10 a D-E8-17; RF-03a e RF-22 ampliados); desvios em §13.4 · v1.58 E9: PRD em rascunho (escala) · v1.59 E9: PRD v1.0 aprovado (memória contra compactação, amostra de 170 sessões) · v1.60 E9 concluída (M9.1 a M9.7; D-E9-1 a D-E9-17); desvios em §13.4 · v1.61 E10: PRD em rascunho (uso local no Claude Code; assume D19 como D-E10-1 e D22 como D-E10-11) · v1.62 E10: PRD v1.0 aprovado; D-E10-1 a D-E10-11 decididas (D19: US$ 0,30 na M10.1 e 1,50 na M10.6; D22: meta em D-E10-11) · v1.63 E10: M10.1 entregue (US$ 0,2261); D-E10-12, D-E10-13 e variante de D-E10-3 propostas · v1.64 E10: PRD v1.1 e M10.1 aprovados; D-E10-12, D-E10-13 e variante de D-E10-3 decididas · v1.65 E10: M10.2 aprovada por critérios; D-E10-14 decidida · v1.66 E10: M10.3 aprovada por critérios · v1.67 E10: M10.4 aprovada por critérios · v1.68 E10: M10.5 aprovada por critérios · v1.69 E11: PRD em rascunho · v1.70 E11: PRD v1.0 aprovado · v1.71 E11: M11.1 entregue · v1.72 E11: M11.1 aprovada (D-E11-13) · v1.73 E11: M11.2 aprovada por critérios; D-E11-14 e D-E11-15 propostas · v1.74 E11: D-E11-14 decidida; D-E11-4 reaberta; D-E11-15 com nova proposta · v1.75 E11: D-E11-4 revista e D-E11-15 decididas; M11.2 reaberta · v1.76 E11: M11.2 aprovada por critérios de novo · v1.77 E11: M11.3 aprovada por critérios; D-E11-16 e D-E11-17 decididas · v1.78 E11: M11.4 (piloto) aprovada por critérios · v1.79 E11: M11.5 e M11.7 aprovadas (D-E11-11: ampliação a 50) · v1.80 E11 concluída (merge `ea7a394`, tag `e11-rag-comparacao`); desvios em §13.4 · v1.81 D18 alterada pelo responsável: `consolidation` em Haiku por padrão

---

## Sumário

1. Contexto e problema
2. Objetivos e métricas de sucesso
3. Não-objetivos
4. Usuários e casos de uso
5. Diagnóstico do estado atual
6. Fontes de dados / insumos
7. Requisitos funcionais
8. Requisitos não funcionais
9. Arquitetura proposta
10. `consolidation`
11. Leitura
12. Integridade e `recovery`
13. Plano de implementação — macroetapas
14. Riscos e mitigação
15. Decisões
16. Referências

Convenção de idioma: o texto é em português; termos da arquitetura, ferramentas, campos, tabelas e
títulos de memórias são em inglês e aparecem em `código` (D14).

---

## 1. Contexto e problema

Um agente LLM perde o que aprendeu ao fim de cada sessão. As soluções de memória existentes
resolvem parte do problema e criam outras:

1. **Fato obsoleto ao lado do vigente:** quando um fato muda, a busca traz a versão antiga e a
   nova juntas, e o LLM nem sempre escolhe a vigente (M1).
2. **Manutenção que degrada:** memórias mantidas pelo próprio agente perdem precisão nas
   atualizações de conhecimento (M2).
3. **Histórico perdido:** soluções que sobrescrevem ou apagam o fato antigo não conseguem
   responder "por que mudou?" nem "o que era antes?" (M3).
4. **Busca por similaridade:** *embeddings* aproximam frases com negação oposta e não distinguem
   "trata do mesmo assunto" de "responde à mesma pergunta" (M4).
5. **Ligações de versão erradas:** quando um LLM decide que um fato substitui outro, um erro
   corrompe a cadeia sem que ninguém perceba (M5).

**Problema central:** dar a um agente LLM uma memória que entregue o estado vigente primeiro,
guarde o histórico e o motivo de cada fato sem carregá-los à toa, e que se mantenha consistente
quando os fatos mudam.

## 2. Objetivos e métricas de sucesso

| # | Objetivo | Métrica / critério |
|---|---|---|
| O1 | **Estado vigente primeiro** | Em perguntas de atualização de conhecimento, a resposta usa a `memory` vigente; taxa de resposta obsoleta medida na E5 contra a alternativa simples, meta numérica em D22 |
| O2 | **Histórico e motivo rastreáveis** | De qualquer `head` se chega à raiz da árvore e a todos os `event`s de cada `memory`; verificação de integridade com 0 ligações quebradas |
| O3 | **Leitura por seleção** | `list_heads()` entrega `id`, `title` e `previous` de cada `head`; a `memory` escolhida entra no contexto como uma *skill*: `trigger`s, `title` da `previous` e o texto datado dos seus `event`s; nunca os outros sucessores da `previous` (D6, D-E6-2). *E7:* a leitura também roda no *harness* do projeto (`llm-memory ask`), que confere toda resposta antes de devolvê-la (RF-29) |
| O4 | **Consistência sob falha** | Queda em qualquer passo da gravação ou da saída da `surface` deixa um estado que a `recovery` corrige; testado por injeção de falha em cada passo *E1 (D-E1-16):* cada gravação é uma transação; a queda deixa o estado anterior. |
| O5 | **Custo conhecido** | Custo de API por `event` ingerido e por `consolidation` medido e registrado na E5 |

## 3. Não-objetivos

- Busca por *embeddings* ou banco vetorial (D7).
- Uso por vários usuários ou servidor remoto; o uso é local, um processo (D15).
- Edição humana dos arquivos de memória (D15).
- Banco de grafo dedicado (Neo4j, FalkorDB, Kuzu): as ligações são uma árvore simples (§9.3).
- Implementar os objetos da metodologia de gestão em `gestao-projetos/metodologia_memoria_projetos`;
  o projeto é independente (D16).
- Interface gráfica.

## 4. Usuários e casos de uso

| Usuário | Caso de uso |
|---|---|
| Agente LLM (cliente MCP) | Consulta a memória pelas ferramentas de leitura e registra `event`s novos |
| Responsável (operador) | Roda a `consolidation` periódica, a verificação de integridade e a avaliação pela CLI |

- **UC1 – Registrar um `event`:** o agente envia o texto de um acontecimento; o sistema guarda o
  `event` completo e cria uma ou mais `memory` `pending`.
- **UC2 – Responder com o estado vigente:** o agente lê os `title`s em `list_heads()`, abre só a
  `memory` relevante e responde.
- **UC3 – Ver o histórico:** a partir de um `head`, o agente segue `previous` um salto por vez.
- **UC4 – Saber o motivo:** o agente abre os `trigger`s de uma `memory` e, se precisar, o `event`
  completo.
- **UC5 – Consolidar:** novas `memory` encontram seu lugar nas árvores (`merge`, `supersede`,
  `branch`, `late event`, `new root`). *E1 (D-E1-17):* sem `title coincidence`.
- **UC6 – Recuperar após falha:** ao iniciar, o sistema corrige estados intermediários. *E1 (D-E1-16):* o SQLite desfaz a transação interrompida; não há `recovery` próprio.

## 5. Diagnóstico do estado atual

### 5.1 Fluxo atual (reconstruído a partir do código)

Não há sistema nem código anterior: o projeto começa do zero. A arquitetura vem da sessão de
desenho de 09 a 11/12/2026, registrada nas decisões D1–D16 (§15).

### 5.2 O que funciona bem e deve ser preservado

Nas soluções pesquisadas, três ideias se mostraram úteis e foram adotadas:

- marcar um fato como superado em vez de apagá-lo (Graphiti, *Memory of Memory*);
- guardar a origem de cada fato (episódios do Graphiti);
- leitura progressiva, como a descoberta de *skills*: primeiro nomes, depois conteúdo.

### 5.3 Problemas encontrados (com evidência)

**Memória de agentes (M)**

| ID | Problema | Evidência | Impacto |
|---|---|---|---|
| M1 | Fato antigo e correção recuperados juntos; o LLM escolhe errado | *When Retrieval Is Not Enough*, arXiv 2610.36308 (preprint, não revisado) | Resposta desatualizada |
| M2 | Memória mantida pelo agente perde acurácia nas atualizações: 92% → 77% no subconjunto *knowledge update* do LongMemEval | *Supersede*, arXiv 2606.27472 (preprint, não revisado) | Manutenção é o gargalo, não a compreensão |
| M3 | Atualização por sobrescrita perde a linhagem; o Mem0 2.0 passou a só acrescentar, sem sucessão | Mem0, arXiv 2504.19413; notas sobre o Mem0 2.0 (abril de 2026) | Sem "o que era antes" nem "por quê" |
| M4 | *Embeddings* aproximam frases com negação oposta; similaridade não equivale a "mesma pergunta" | Análise do desenho, sem medição neste projeto | Consolidação e busca erram em silêncio |
| M5 | Ligações de versão inferidas por LLM, sem precisão medida; cadeias não se formam com extrator fraco | *Agent Zero Memory*, arXiv 2608.29606; *Memory of Memory*, arXiv 2609.25054 (preprints) | Cadeia corrompida sem aviso |
| M6 | Kuzu, banco de grafo embutido, foi arquivado em 10/2025; o Graphiti marcou o suporte como obsoleto | The Register (14/10/2025); PyPI `graphiti-core` 0.29.3 | Dependência de grafo é risco de manutenção |

## 6. Fontes de dados / insumos

| Insumo | Origem | Situação |
|---|---|---|
| `event`s | Texto enviado pelo agente (ferramenta `ingest_event`) ou pela CLI | A definir o formato na E2 |
| LLM para `ingestion` e `consolidation` | API da Anthropic (SDK oficial em Python) | Haiku 5.5 na extração de `title`s e `trigger`s e, desde 18/12/2026, também na `consolidation` (D18, alterada); custo real com orçamento em D19 |
| Avaliação | LongMemEval (*knowledge update*), MemoryAgentBench (*FactConsolidation*) | Não verificados neste projeto; conferir licença e formato na MN.1 da E5 |

## 7. Requisitos funcionais

### 7.1 `ingestion` (`llm_memory.ingestion`)

- **RF-01** Todo `event` é guardado completo no SQLite: `text`, `occurred_at`, `source`,
  `received_at` (D3). `occurred_at` e `received_at` são metadados e não entram em nenhuma decisão
  (D10). *E2 (D-E2-2):* o `text` é gravado com fim de linha `\n` e em NFC.
- **RF-02** O LLM extrai de 1 a N `memory` de cada `event`; cada uma tem um `title` em inglês, frase
  simples com sujeito, verbo e objeto, que se sustenta sozinho (D1, D14).
- **RF-03** Cada `memory` tem, por `event`, um `trigger`: a lista dos `excerpts` literais do
  `event` que justificam o `title`, escolhidos pelo LLM (D2).
- **RF-03a** Cada `trigger` tem também uma `description`: síntese telegráfica do `excerpt`, conferida por código (toda palavra nos `excerpts` ou no `title`, salvo abreviatura de mês e número de ordinal); palavra fora marca o `trigger` como paráfrase, sem recusar; vazia é recusada (E8, D-E8-10, D-E8-15).
- **RF-04** O código confere que cada `excerpt` aparece literalmente no texto do `event`; se algum
  não aparecer, pede nova seleção ao LLM, até o limite de D20.
- **RF-05** Cada `memory` nova vira um `head` `pending` (`consolidated: false`) em `heads/`.
- **RF-06** `collision`: se já existe arquivo com o mesmo `title`, a `memory` nova é gravada com
  sufixo no nome e o campo `collides_with`, e a `consolidation` a trata primeiro (D13). *E1 (D-E1-17):* sem sufixo nem `collides_with`: `title` igual a um `head` existente é achado por consulta (`ids_for_title`) e a `consolidation` o trata primeiro.
- **RF-07** `event` que modifica algo de forma explícita dispara a `consolidation` já na
  `ingestion` (D9). *E2 (D-E2-6):* fica para a E3.

### 7.2 `consolidation` (`llm_memory.consolidation`)

- **RF-08** Passo 1: o LLM compara o `title` novo com os `title`s dos `head`s.
- **RF-09** Passo 2: para cada `head` relacionado, uma consulta traz o caminho até a raiz, e o LLM
  identifica onde a `memory` nova se encaixa.
- **RF-10** Passo 3: o LLM compara os `trigger`s ou os `event`s para decidir o resultado.
- **RF-11** Resultados e efeitos (§10.2): `merge`, `supersede`, `branch`, `late event`,
  `new root`.
- **RF-12** `title coincidence`: títulos iguais sem relação levam o LLM a renomear uma das
  `memory` (D13). ***Removido** pelo responsável em 13/12/2026 (D-E1-17).*
- **RF-13** A `consolidation` roda na `ingestion` (RF-07), periodicamente (D21) e na leitura
  (RF-21). *E1 (D-E1-19):* sem a consolidação na leitura: só na `ingestion` e periódica.
- **RF-14** Toda ligação registra quem a criou em `linked_by` (`ingestion`, `read`, `periodic`). *E1 (D-E1-19):* `linked_by` só `ingestion` ou `periodic`.
- **RF-15** A `consolidation` nunca liga por `supersede` `memory` que são `siblings` (mesmo
  `event`).

### 7.3 Armazenamento (`llm_memory.storage`)

- **RF-16** `head`s ficam em `.md` numa única pasta `heads/`; nome do arquivo = `title`; o `title`
  também fica no arquivo (D8). *E1 (D-E1-16):* os `head`s ficam na tabela `heads` do SQLite; sem `.md`.
- **RF-17** `memory` `superseded` e `isolated`, `event`s e `trigger`s ficam no SQLite (D8). *E1 (D-E1-16):* os `head`s também.
- **RF-18** Toda ligação usa `id` estável, válido nos `.md` e no SQLite.
- **RF-19** Saída da `surface` em ordem fixa, e `recovery` na inicialização (§12). *E1 (D-E1-16):* a saída da `surface` é uma transação; sem `recovery`.
- **RF-20** Imutabilidade (§12.1).

### 7.4 Leitura e servidor MCP (`llm_memory.read`, `llm_memory.mcp_server`)

- **RF-21** Se o agente abre uma `memory` `pending`, ela é consolidada antes de ser entregue; se
  sair da `surface`, não é entregue (D9). ***Removido** pelo responsável em 13/12/2026 (D-E1-19):* um `pending` aberto é entregue como está, com `consolidated: false`.
- **RF-22** `list_heads()` devolve `id` e `title` de cada `head`, e `previous` quando existe (E6), e as `description`s dos seus `trigger`s, com o prefixo `[paraphrase] ` nas marcadas (E8).
- **RF-23** `open_memory(id)` devolve os `trigger`s de cada `event`, a `previous` e o seu `title`, e
  os `event`s com `id`, data e texto; acima de 20.000 caracteres, só as janelas de 1.000 em torno
  dos `excerpt`s, com `truncated` (E6, D-E6-2, D-E6-3).
- **RF-24** `open_event(id)` devolve `text`, `occurred_at`, `source` e os `title`s das `siblings`;
  serve ao `event` cortado (E6, D-E6-10).
- **RF-25** Um servidor MCP local expõe `list_heads`, `open_memory`, `open_event` e
  `ingest_event`.
- **RF-26** Uma `memory` nunca expõe os outros sucessores da sua `previous` (D6).

### 7.5 Operação (`llm_memory.cli`)

- **RF-27** CLI com `ingest`, `consolidate` (periódica), `check` (integridade) e `serve` (MCP). *E5a, E7:* também `eval` (avaliação) e `ask` (pergunta respondida pelo *harness*, só leitura; código 7 no limite de turnos).
- **RF-28** `check` lista ligações quebradas, `.md` duplicados no SQLite e `pending` sem
  `trigger`, sem alterar nada.
- **RF-29** (E7) O *harness* (`llm_memory.harness`) lê a memória por seleção, responde e, antes de devolver, faz um turno obrigatório de conferência (até 4 turnos de ferramentas a mais); no limite de turnos não há resposta e a fase (`read` ou `check`) fica visível, sem devolver a resposta não conferida (D-E7-3, D-E7-4). O servidor MCP continua sem conferência (D-E7-2).

## 8. Requisitos não funcionais

| ID | Requisito |
|---|---|
| RNF-01 | **Local:** um processo, Windows como plataforma principal; Python e SQLite da biblioteca padrão |
| RNF-02 | **Sem custo em teste:** a suíte usa um cliente LLM falso; nenhum teste chama a API |
| RNF-03 | **Segredos:** a chave da API vem de variável de ambiente e nunca aparece em log, arquivo ou histórico |
| RNF-04 | **Nomes de arquivo:** `title` vira nome de arquivo válido no Windows (caracteres proibidos, maiúsculas e minúsculas equivalentes, tamanho máximo) sem perder a `collision` ***Obsoleto** desde D-E1-16 (sem `.md`).* |
| RNF-05 | **Desempenho:** `list_heads()` em até 1 s com 5.000 `head`s |
| RNF-06 | **Rastreabilidade:** cada decisão da `consolidation` é registrada com resultado, `memory` envolvidas e `linked_by` |
| RNF-07 | **Idioma:** termos, ferramentas, campos e `title`s em inglês; `excerpts` no idioma do `event` |
| RNF-08 | **Testes:** cada regra com teste nomeado e mutação registrada (skill prd-etapas, §7) *E1 (D-E1-18):* mutação só para regras de integridade; cobertura ≥ 90%. |

## 9. Arquitetura proposta

### 9.1 Fluxo

```mermaid
flowchart LR
  A[Agente / CLI] -->|ingest_event| I[ingestion]
  I -->|event, triggers| DB[(SQLite: depths)]
  I -->|pending head| H[(SQLite heads: surface)]
  H --> C[consolidation]
  DB --> C
  C -->|merge, supersede, branch, new root| H
  C -->|superseded, isolated| DB
  A -->|list_heads, open_memory, open_event| R[read]
  R --> H
  R --> DB
```

### 9.2 Organização de pastas

```text
memoria-llm/
├── pyproject.toml
├── src/llm_memory/
│   ├── storage/        SQLite (heads, memories, events, triggers), ids, check
│   ├── ingestion/      extração, verificação de excerpts, collision
│   ├── consolidation/  passos 1–3, resultados, rename, merge
│   ├── read/           list_heads, open_memory, open_event
│   ├── llm.py          cliente da API e cliente falso para testes
│   ├── mcp_server.py
│   └── cli.py
├── tests/
├── docs/PRDs/
└── WORKLOG.md
```

Os dados ficam fora do repositório, numa pasta definida por variável de ambiente, com
`memory.db` (*E1, D-E1-16:* sem `heads/`).

### 9.3 Modelo de dados

**Ligações** (D4, D5): `event` ⇅ `memory` (origem; `memory` que compartilham um `event` são
`siblings`) e `memory` → `previous` (a que torna a outra obsoleta, ou a refina, aponta para ela).
As `memory` formam árvores: no máximo uma `previous`, vários sucessores; `head`s são as folhas.

**`head`** (`heads/<title>.md`):

```markdown
---
id: 87
title: Ana lives in Santos.
previous: 42
events: [31, 58]
consolidated: true
---
## Event 31
- Ana contou que estava cansada da cidade
- decidiu se mudar para Santos
```

O corpo é cópia dos `trigger`s; a referência é a tabela `triggers`.

*E1 (D-E1-16):* o `head` é uma linha da tabela **`heads`** (`id`, `title`, `previous_id`, `linked_by`, `consolidated`; índice não único em `title`); `events` e trechos vêm de `triggers`. O exemplo `.md` acima fica como registro do desenho original. Tabela `memory_ids` aloca os `id`s de `heads` e `memories` (D-E1-3); `memories` ganhou `merged_into` (D-E1-10). Esquema na §5.0 do PRD da E1.

**`events`**

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | INTEGER PK | Identificador estável |
| `text` | TEXT | Texto completo |
| `occurred_at` | TEXT | Quando aconteceu (metadado) |
| `source` | TEXT | Origem (conversa, documento) |
| `received_at` | TEXT | Quando chegou (metadado) |

**`memories`** (`superseded` e `isolated`)

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | INTEGER PK | O mesmo `id` que a `memory` tinha como `head` |
| `title` | TEXT | Frase em inglês |
| `previous_id` | INTEGER | Ligação → `previous`; indexada |
| `isolated` | INTEGER | 1 para `late event` |
| `linked_by` | TEXT | `ingestion`, `read` ou `periodic` |

**`triggers`** (ligação `event` ⇅ `memory`, inclusive dos `head`s)

| Coluna | Tipo | Descrição |
|---|---|---|
| `event_id` | INTEGER | PK composta |
| `memory_id` | INTEGER | PK composta |
| `excerpts` | TEXT | Lista JSON de trechos literais |

## 10. `consolidation`

### 10.1 Passos

1. Comparar o `title` novo com os `title`s dos `head`s (`collision` primeiro).
2. Para cada `head` relacionado, trazer o caminho até a raiz.
3. Comparar os `trigger`s ou `event`s e decidir.

### 10.2 Resultados

| Resultado | Efeito | Onde fica a `memory` nova |
|---|---|---|
| Trata da mesma coisa que o `head` H (título igual ou não) | `merge`: o `event` passa a ser de H; H mantém `id` e `title`; o `.md` novo é apagado | `surface` (H) |
| Torna H obsoleto | `supersede`: aponta para H; H desce para as `depths` | `surface` |
| Relacionada, sem tornar nada obsoleto | `branch` a partir da `memory` mais específica do caminho | `surface` |
| Corresponde a uma `memory` antiga que já existe | `late event`, sem ligação com a árvore | `depths`, `isolated` |
| Sem relação | `new root` | `surface` |

`title coincidence`: títulos iguais sem relação → o LLM renomeia uma das duas e a `consolidation`
segue. ***Removido** em 13/12/2026 (D-E1-17): `head`s com o mesmo `title` coexistem.*

*E1 (D-E1-10, D-E1-16):* no `merge`, a `memory` nova vai para `memories` com `merged_into = H` e seus `trigger`s são copiados para H, numa transação.

## 11. Leitura

| Ferramenta | Devolve | Fonte |
|---|---|---|
| `list_heads()` | `id`, `title` e `previous` (quando existe) de cada `head` | SQLite |
| `open_memory(id)` | `trigger`s por `event`, `previous` e `previous_title`, `event`s com data e texto (cortado acima de 20.000 caracteres) | SQLite |
| `open_event(id)` | `text`, `occurred_at`, `source`, `title`s das `siblings` | SQLite |
| `ingest_event(text, occurred_at, source)` | `id`s do `event` e das `memory` criadas | — |

`memory` `isolated` não são alcançadas pelas ferramentas de leitura (D25).

*E1 (D-E1-19):* sem consolidação na leitura: `open_memory` de um `pending` o entrega como está, com `consolidated: false`.

## 12. Integridade e `recovery`

### 12.1 Imutabilidade

- `memory` nas `depths` nunca mudam; `event`s e `trigger`s nunca mudam.
- Um `head` muda só ao passar de `pending` para `consolidated`, ao ser renomeado por
  `title coincidence` e ao receber um `event` por `merge`.

### 12.2 Saída da `surface` (`superseded` ou `isolated`)

1. Insere a `memory` no SQLite e confirma a transação.
2. Grava o `.md` novo, se houver.
3. Apaga o `.md` antigo.

### 12.3 `recovery`

Na inicialização, todo `.md` cujo `id` já esteja no SQLite é apagado. A concorrência é coberta
pela transação do SQLite (processo único, RNF-01).

### 12.4 Desde a E1 (D-E1-16)

Os `head`s estão no SQLite: criar um `head` e tirar uma `memory` da `surface` são uma transação cada, e uma queda deixa o estado anterior. Não há `recovery` próprio; as §12.2 e §12.3 ficam como registro. Na §12.1, o `head` muda só ao ser consolidado e ao receber um `event` por `merge` (o `rename` saiu, D-E1-17).

## 13. Plano de implementação — macroetapas

### 13.1 Visão geral

```mermaid
flowchart LR
  E0[E0 Fundação] --> E1[E1 Armazenamento]
  E1 --> E2[E2 Ingestion]
  E2 --> E5a[E5a Medição antecipada]
  E5a --> E3[E3 Consolidation]
  E3 --> E4[E4 Leitura e MCP]
  E4 --> E5b[E5b Avaliação]
  E5b --> E6[E6 Leitura e extração]
  E6 --> E7[E7 Harness e conferência]
  E7 --> E8[E8 Síntese no list_heads]
```

| # | Macroetapa | Pergunta que responde | Entregáveis principais | Critério de saída | Esforço |
|---|---|---|---|---|---|
| **E0** | **Fundação** | “Consigo rodar o projeto do zero nesta máquina?” | `pyproject.toml`, pacote `llm_memory`, CLI esqueleto, configuração por variável de ambiente, lint, formatação, pytest | Ambiente recriado do zero e suíte vazia passando com lint limpo | 1 d |
| **E1** | **Armazenamento** | “Os dados sobrevivem a qualquer queda sem ficar inconsistentes?” | SQLite (`events`, `memories`, `triggers`), `head` `.md`, `id`s, nomes de arquivo (RNF-04), saída da `surface`, `recovery`, `check` | Injeção de falha em cada passo de §12.2 seguida de `recovery` deixa `check` sem problemas (O4) | 3 d |
| **E2** | **Ingestion** | “Um `event` vira `memory` com `trigger`s literais?” | Cliente LLM (real e falso), extração, verificação de `excerpts`, `head` `pending` por `create_head`, `title` repetido achado por `ids_for_title` (sem sufixo nem `collides_with`, D-E1-17), normalização do fim de linha do `event`, `ingest` na CLI | `event`s de teste viram `pending` com `excerpts` conferidos; ensaio real dentro do orçamento (D19) | 3 d |
| **E5a** | **Medição antecipada** | “A sucessão bate a memória plana num teste pequeno?” | Consolidação mínima descartável (só `supersede` e `new root`, um *prompt*), subconjunto do LongMemEval *knowledge update*, comparação com memória plana, custo | Números registrados e decisão do responsável de seguir, ajustar ou parar; dentro do orçamento (D19) | 2 d |
| **E3** | **Consolidation** | “`memory` novas encontram seu lugar na árvore?” | Passos 1–3, os cinco resultados (`merge`, `supersede`, `branch`, `late event` com `isolated`, `new root`), cada um numa transação sobre os primitivos da E1; consolidação na `ingestion` e periódica; registro das decisões (RNF-06). Sem `rename` (D-E1-17) e sem consolidação na leitura (D-E1-19) | Cada resultado de §10.2 coberto por teste com o cliente falso, com falha em `before_commit` por resultado (sem nova matriz de quedas); ensaio real registrado | 3 d |
| **E4** | **Leitura e MCP** | “Um agente consegue usar a memória?” | `list_heads` (sobre `heads_list`), `open_memory`, `open_event`, `ingest_event`, servidor MCP; `pending` entregue com `consolidated: false` (sem consolidação na leitura, D-E1-19) | Um cliente MCP conecta, registra um `event` e lê o histórico de um `head` | 2 d |
| **E5b** | **Avaliação** | “A memória responde com o estado vigente melhor que a alternativa simples?” | Harness da E5a ampliado, LongMemEval *knowledge update* completo (MemoryAgentBench só se a E5a indicar), comparação com memória plana, custo por `event` | O1 e O5 medidos e registrados; meta de D22 atingida ou desvio explicado | 3 d |
| **E6** | **Leitura por seleção e extração com valores** | “Com a leitura no modelo de *skill* e `title`s que carregam o valor, o agente responde com o estado vigente pelo menos tão bem quanto a memória plana com datas, também numa base com distratores?” | Extração v2 (`title` com o valor e a ocorrência), `list_heads` com `previous`, `open_memory` com a `memory`, o `title` da `previous` e os `event`s (texto e data), `INSTRUCTIONS` novas, juiz Sonnet, distratores no `eval` | Meta de D-E6-9 (D22) atingida ou desvio explicado, com distratores | ≈ 1,75 d |
| **E7** | ***Harness* com conferência antes de responder** | “Com o laço do agente dentro da memória e uma conferência obrigatória antes de responder, o agente deixa de inferir sem base, sem perder respostas certas, em perguntas inéditas?” | `harness.py` (leitura e conferência), `llm-memory ask`, `eval` com a resposta antes e depois da conferência, juiz com 4 rótulos | Meta de D-E7-6 (D22) atingida ou desvio explicado, em perguntas inéditas | ≈ 2 d |
| **E9** | **Escala: memória contra compactação** | “Num histórico muito acima da janela de contexto, a memória responde melhor que um LLM que compacta o próprio contexto, com custo por `event` e por resposta que não cresce com o histórico?” | Busca FTS5 em memória, candidatos da `consolidation` por busca, `search_heads` no *harness* e no MCP, condições `compacted` e `raw_truncated`, `eval` no `longmemeval_m` | Meta de D-E9-7 atingida ou desvio explicado | ≈ 3,25 d |
| **E10** | **Uso local no Claude Code** | “Ligada ao Claude Code sem mudar nada do que foi medido, a memória grava as conversas reais e responde com conferência no uso diário?” | Conversor da transcrição, gravação por hooks, subagente `memoria` com a conferência imposta por hook, skill de operação, pacote global | Meta de D-E10-11 atingida ou desvio explicado, no uso real | ≈ 4 d + 3 dias de uso |

### 13.2 Sequência e paralelismo

- **Caminho crítico:** E0 → E1 → E2 → E5a → E3 → E4 → E5b (E5a incluída em 13/12/2026: testar a hipótese antes de construir a `consolidation` completa).
- **Em paralelo:** nenhum previsto. Sem consolidação na leitura (D-E1-19), a E4 depende só da E1 e da E3 (`ingest_event`); a divisão da E4 em duas deixa de ser necessária.
  consolidação na leitura (RF-21) depende da E3; separar a E4 em duas fica para o PRD dela.

### 13.3 Marcos de valor

| Marco | Ao fim de | Valor entregue |
|---|---|---|
| Base confiável | E1 | Armazenamento que não fica inconsistente |
| Hipótese testada | E5a | **Concluída** (13/12/2026): PRD v1.0; M5a.1 e M5a.4 aprovadas pelo responsável; M5a.2 e M5a.3 aprovadas por critérios; D-E5a-1 a D-E5a-9 decididas; Definition of Done assinada; decisão: **seguir para a E3** (“seguir para a E3, DoD assinada, pode fazer merge e tag”); merge `6f83bc5` em `feat/memoria-llm`, tag `e5a-medicao-antecipada` | [PRD-E5a-medicao-antecipada.md](PRD-E5a-medicao-antecipada.md) |
| Memória que aprende | E3 | `event`s viram árvores consolidadas |
| Memória utilizável | E4 | Agente usa a memória por MCP |
| Resultado medido | E5b | Evidência de que o estado vigente vem primeiro |

### 13.4 Situação das etapas

| Etapa | Situação (13/12/2026) | Onde |
|---|---|---|
| PRD mãe | **Aprovado** v1.0 (11/12/2026) | Este arquivo, WORKLOG |
| E0 | **Concluída** (12/12/2026): PRD v1.3, M0.1 a M0.4 aprovadas, Definition of Done assinada; merge `24d03c4` em `feat/memoria-llm`, tag `e0-fundacao` | [PRD-E0-fundacao.md](PRD-E0-fundacao.md) |
| E1 | **Concluída** (13/12/2026): PRD v1.1; M1.1 aprovada pelo responsável; M1.2 a M1.6 aprovadas por critérios; M1.7 substituída pela M1.8 (`head`s no SQLite, D-E1-16 a D-E1-19), aprovada pelo responsável; Definition of Done assinada; merge `0fd42a0` em `feat/memoria-llm`, tag `e1-armazenamento` | [PRD-E1-armazenamento.md](PRD-E1-armazenamento.md) |
| E2 | **Concluída** (13/12/2026): PRD v1.0; M2.1 e M2.5 aprovadas pelo responsável; M2.2 a M2.4 aprovadas por critérios; D-E2-1 a D-E2-9 decididas; Definition of Done assinada (README removido); merge `de27679` em `feat/memoria-llm`, tag `e2-ingestion` | [PRD-E2-ingestion.md](PRD-E2-ingestion.md) |
| E5a | **PRD v1.0 e M5a.1 aprovados** (13/12/2026): D-E5a-1 a D-E5a-9 decididas; piloto em 5 perguntas (US$ 0,144): sucessão 5 de 5 `current`, plana 3 de 5; M5a.2 e M5a.3 aprovadas por critérios (13/12/2026); próximo: M5a.4 | [PRD-E5a-medicao-antecipada.md](PRD-E5a-medicao-antecipada.md) |
| E3 | **Concluída** (13/12/2026): PRD v1.0; M3.1 e M3.5 aprovadas pelo responsável; M3.2 a M3.4 aprovadas por critérios; D-E3-1 a D-E3-9 decididas (D-E3-10 retirada); Definition of Done assinada; merge `e503c4f` em `feat/memoria-llm`, tag `e3-consolidation` | [PRD-E3-consolidation.md](PRD-E3-consolidation.md) |
| E4 | **Concluída** (13/12/2026): PRD v1.1; M4.1 e M4.5 aprovadas pelo responsável; M4.2 a M4.4 aprovadas por critérios; D-E4-1 a D-E4-5 decididas; Definition of Done assinada; merge `c777cdc` em `feat/memoria-llm`, tag `e4-leitura-mcp` | [PRD-E4-leitura-mcp.md](PRD-E4-leitura-mcp.md) |
| E5b | **Concluída** (14/12/2026): PRD v1.0; M5b.1 e M5b.4 aprovadas pelo responsável; M5b.2 e M5b.3 aprovadas por critérios; D-E5b-1 a D-E5b-9 decididas; ensaio em 26 perguntas reservadas: meta (a) do O1 atingida, (b) não (`agent` 19 × `flat_dated` 22; desvio aceito); Definition of Done assinada; merge `6725eae` em `feat/memoria-llm`, tag `e5b-avaliacao` | [PRD-E5b-avaliacao.md](PRD-E5b-avaliacao.md) |
| E6 | **Concluída** (14/12/2026): PRD v1.0; M6.1 e M6.5 aprovadas pelo responsável; M6.2 a M6.4 aprovadas por critérios; D-E6-1 a D-E6-10 decididas; ensaio com 4 distratores em 10 perguntas: meta de D-E6-9 não atingida na parte (b) (`agent` 9 × `flat_dated` 10; desvio aceito); Definition of Done assinada; merge em `feat/memoria-llm`, tag `e6-leitura-extracao` | [PRD-E6-leitura-extracao.md](PRD-E6-leitura-extracao.md) |
| E7 | **Concluída** (14/12/2026): PRD v1.0; M7.1 e M7.5 aprovadas pelo responsável; M7.2 a M7.4 aprovadas por critérios; D-E7-1 a D-E7-9 decididas; ensaio com 4 distratores em 14 perguntas inéditas: meta de D-E7-6 atingida (`agent_checked` 14 × `flat_dated` 14, 0 regressões); US$ 0,83 de US$ 1,00; Definition of Done assinada; merge `0ff544c` em `feat/memoria-llm`, tag `e7-harness-conferencia` | [PRD-E7-harness-conferencia.md](PRD-E7-harness-conferencia.md) |
| E8 | **Concluída** (15/12/2026): PRD v1.0; M8.1, M8.10 e M8.11 aprovadas pelo responsável; M8.2 a M8.5, M8.7 e M8.9 por critérios; M8.6 substituída pela M8.7, M8.8 interrompida; D-E8-1 a D-E8-17 decididas; ensaio com 10 distratores: 8 perguntas (M8.10, desvio aceito) e 15 inéditas (M8.11, meta de D-E8-17 atingida); US$ ≈ 6,05; Definition of Done assinada; merge `d72a83b` em `feat/memoria-llm`, tag `e8-sintese-list-heads` | [PRD-E8-sintese-list-heads.md](PRD-E8-sintese-list-heads.md) |
| E9 | **Concluída** (15/12/2026): PRD v1.0; M9.1, M9.5 e M9.7 aprovadas pelo responsável; M9.2 a M9.4 e M9.6 por critérios; D-E9-1 a D-E9-17 decididas; busca FTS5 nos candidatos da `consolidation` e `search_heads` na leitura; ensaio em 3 perguntas do `longmemeval_m` com 170 sessões; desvio aceito na meta (b) de D-E9-7; merge e tag `e9-escala` | [PRD-E9-escala.md](PRD-E9-escala.md) |
| E10 | **M10.6 em andamento** (16/12/2026): instalação real feita; uso real de 3 dias úteis a partir de 17/12/2026 | [PRD-E10-uso-local.md](PRD-E10-uso-local.md) |
| E11 | **Concluída** (18/12/2026; merge `ea7a394`, tag `e11-rag-comparacao`): M11.1 a M11.5, M11.7 (ampliação a 50) e M11.6 (encerramento) aprovadas; D-E11-1 a D-E11-18 decididas; resultado nas 43 inéditas: memória 39 × `rag` 33 (p = 0,031), `flat_dated` 32; pendentes: rodada em Sonnet (D-E11-12), achados 23 e 24 | [PRD-E11-rag-comparacao.md](PRD-E11-rag-comparacao.md) |

**Resultado e lições da E9** (15/12/2026; PRD da E9 e [WORKLOG-E9-escala.md](../worklog/WORKLOG-E9-escala.md)):
- O1/O5 em escala, 3 perguntas do `longmemeval_m` com 170 sessões (≈ 600 mil *tokens*): `agent_checked` 3 `correct`, `flat_dated` 3, `compacted` 2 (o resumo perdeu 2 de 5 itens em `4f54b7c9`), `raw_truncated` 0 (a evidência fica fora das 150 mil últimas). Direção, não número fino.
- Leitura: entrada do `agent_checked` de 12,7 mil, 34,0 mil e 18,1 mil *tokens*, contra ≈ 65–69 mil do `flat_dated` e ≈ 150 mil do `raw_truncated`.
- Custo da `consolidation` por `event` com a busca: US$ 0,0044 (até 60 `head`s), 0,0078 (61–300), 0,0100 (301–600), 0,0108 (601–900); na E8, sem busca, 0,0401 até 539. Meta (a): razão 1,27 e 1,45 (limite 1,5).
- `new_root` em 98,7% das decisões: as sessões do `_m` tratam de assuntos sem relação entre si e ≈ 29% das `memory` são conhecimento geral dito pelo assistente (`--full-sessions`); análise por títulos não achou duplicatas perdidas. A `consolidation` não é exercitada nesse conjunto: medir com e sem ela num conjunto com muitas atualizações do mesmo fato, e não extrair (ou marcar à parte) o que vem do assistente, ficam como candidatos à próxima etapa.
- O5: por resposta `agent_checked` US$ 0,057, `flat_dated` 0,135, `compacted` 0,119, `raw_truncated` 0,300; ≈ US$ 3,7 por pergunta completa no `eval`.

**Desvios da E11 em relação a este PRD** (18/12/2026): ampliação de 20 para 50 perguntas em Haiku (M11.7, D-E11-11) no lugar da rodada em Sonnet (D-E11-12, não autorizada); *chunking* por rodada em vez do corte de 1.200 caracteres do notebook (D-E11-4 revista) e BM25 só com chunks que casam (D-E11-15); orçamento da rodada 1 ampliado para US$ 13,50 e excedido em ≈ US$ 0,7 por estimativa (risco aceito, achado 24); `603deb26` sem resposta (sessão sem fato do usuário, achado 23); defeito da contagem de abstenção corrigido depois da M11.3 (`fix(e11)`).

**Desvios da E9 em relação a este PRD** (15/12/2026):
- Macroetapa nova, fora do plano original; esquema v4 sem mudança; índice FTS5 em memória a cada operação (D-E9-1).
- Meta (b) de D-E9-7 não atingida em 1 de 3 respostas (34,0 mil *tokens*, limite 30 mil); desvio aceito pelo responsável. A meta (a) foi medida só nas 2 perguntas da M9.7.2: o piloto é anterior ao `per_event` (`fix(e9)`).
- D19: gasto real ≈ US$ 11,01 (M9.1.4 0,02; piloto 3,78 de 6; M9.7.2 7,21 de 9), cada execução dentro do orçamento decidido.
- Duração: 1 dia de calendário (estimado 3,25 d úteis).

**Resultado e lições da E8** (15/12/2026; achados 13–35 do PRD da E8):
- O1, 8 perguntas `multi-session` com 10 distratores (M8.10): `agent_plain` 7, `agent` 6, `agent_checked` 7, `flat_dated` 7; (a) e (b) de D-E8-8 falham só em `6d550036` (o `agent` lê “projeto solo” como não liderado; erro estável em 3 ensaios), (c) atingida: a conferência corrige. Desvio aceito pelo responsável.
- O1, 15 perguntas inéditas de 3 tipos (M8.11): `agent_plain` 14, `agent` 14, `agent_checked` 15, `flat_dated` 14; 0 pioras; o único erro (`ec81a493`) tem gabarito discutível e a conferência o corrige.
- A síntese sozinha não melhora o `agent`; ela barateia a leitura (entrada 14.951 → 12.754 *tokens*) e, com a conferência, a resposta entregue não piora em nenhuma pergunta. O ganho de acertos veio de pedir que o agente volte pela `previous` até achar a informação (D-E8-11) e de uma conferência menos cautelosa (D-E8-12).
- Bloquear a paráfrase derrubava ingestões inteiras (M8.8); marcar o `trigger` com `[paraphrase]` (D-E8-15) não perde nada. A conferência por palavras tem falsos positivos de forma (“rewrite”/“re-write”, “booking”/“book”); o de ordinal (“15th”/“15”) foi corrigido.
- Gabaritos discutíveis (`0a995998`, `ec81a493`) erram também no `flat_dated`: limite do *oracle*, não da memória.
- O5: por resposta `agent_plain` US$ 0,0327, `agent` 0,0274, `agent_checked` 0,0439, `flat_dated` 0,0107; US$ 0,17 por pergunta com 10 distratores.

**Desvios da E8 em relação a este PRD** (15/12/2026):
- Macroetapa nova, fora do plano original; RF-03a novo (síntese e marca de paráfrase no `trigger`), RF-22 ampliado; esquema v4 sem migração (D-E8-2).
- Meta de D-E8-8 não atingida nas 8 perguntas da M8.10 (partes a e b); desvio aceito pelo responsável; atingida nas 15 inéditas da M8.11.
- D19: gasto real ≈ US$ 6,05 em 5 execuções pagas (M8.6 1,40 acima do teto de 1,35; M8.7.3 0,41; M8.8 0,31, interrompida; M8.10 1,35; M8.11 2,50) e dois `ask`, cada uma dentro do orçamento decidido.
- Duração: ≈ 2 dias de calendário (estimado 2,25 d úteis).

**Resultado e lições da E7** (14/12/2026; achados 7–16 do PRD da E7):
- O1 (D-E7-6), 14 perguntas inéditas (9 *knowledge update*, 5 de valor anterior de outros tipos) com 4 distratores: `agent` 14 `correct`, `agent_checked` 14, `flat_dated` 14, `succession` 13; (a) 0 regressões e (b) empate: meta atingida. Limite do *harness* nunca atingido.
- A conferência não mudou nenhum rótulo (14 iguais): o `agent` já acertava tudo, então o ensaio prova que ela não estraga respostas certas, mas não mede o conserto de erros. O único conserto medido continua sendo o da E6 (`0ddfec37`, achado 22 do PRD da E6).
- Efeito colateral: a resposta conferida pode ficar mais cautelosa (`69fee5aa`: “38 seria minha inferência”); o juiz a aceitou como `correct`.
- O5: por resposta `succession` US$ 0,0049, `agent` (só leitura) 0,0099, `agent_checked` 0,0183 (≈ 1,85 vez a leitura; *tokens* de entrada 4.521 → 8.115), `flat_dated` 0,0057; US$ 0,0579 por pergunta (previsto 0,068).
- O juiz de 4 rótulos serviu sem ajuste nas perguntas de outros tipos (20 de 20 rótulos conferidos à mão). O erro da `succession` (`69fee5aa`, 37 em vez de 38) é de valor somado depois, sem relação com a conferência.
- Próxima medição do efeito da conferência precisa de perguntas em que o `agent` erra (base maior que o *oracle*).

**Desvios da E7 em relação a este PRD** (14/12/2026):
- Macroetapa nova, fora do plano original, pedida depois da E6; RF-29 novo; O3 e RF-27 ampliados.
- Implementação suspensa pelo responsável depois da aprovação do PRD e retomada no mesmo dia.
- D19: US$ 0,8104 no `eval` e ≈ US$ 0,015 no `ask` real (estimado pelo preço do `eval`); orçamento US$ 1,00.
- Duração: ≈ 1 dia de calendário (estimado 2 d).

**Resultado e lições da E6** (14/12/2026; achados 15–22 do PRD da E6):
- O1 (D-E6-9), 10 perguntas com 4 distratores (38,5 `head`s por pergunta): `agent` 9 `correct`, `flat_dated` 10, `succession` 5; (a) e (c) atingidas, (b) não; desvio aceito pelo responsável.
- O único erro do `agent` (`0ddfec37`) foi inferência sem base: respondeu com o valor “dos últimos meses” a uma pergunta sobre “os três primeiros meses”, sem conferir que a `memory` falava daquele período nem abrir a `previous`. Contribuiu o `title` da `previous`, que perdeu “desde que comecei, há três meses”.
- Um turno de conferência depois da resposta (“cada parte responde exatamente ao pedido, conforme o que foi aberto, sem inferir”) consertou esse erro sem regressão em 19 acertos, a 1,9–2,2 vezes o custo por resposta (achado 22). Como servidor MCP o turno não pode ser imposto: o responsável decidiu integrar a memória ao *harness* do agente, com conferência obrigatória antes de responder.
- O5: US$ 0,00041 por `event`; US$ 0,0044 por chamada de `consolidation` (48% do gasto); por resposta `succession` 0,0058, `agent` 0,0122, `flat_dated` 0,0065 (cerca de 2,2 vezes a E5b, pelos distratores). O `agent` não usou `open_event`; nenhum `event` passou de 20.000 caracteres.
- A base ainda é pequena e quase sem erros a consertar; perguntas de valor anterior inéditas acabaram no *oracle*: a próxima medição precisa de outra fonte.

**Desvios da E6 em relação a este PRD** (14/12/2026):
- Macroetapa nova, fora do plano original, pedida depois do ensaio da E5b; D6 e O3 alterados (D-E6-2).
- D19: M6.1 US$ 0,7603 aceito; ensaio US$ 0,5657 (orçamento US$ 0,90); teste da conferência US$ 0,4755 sem orçamento prévio; E6 US$ 1,8015.
- Juiz do `eval` passa a Sonnet 5.5, com regra nova de abstenção (D-E6-7); `eval` ganha `--haystack` e `--distractors`.
- Duração: ≈ 1 dia de calendário (estimado 1,75 d).

**Resultado e lições da E5b** (14/12/2026; achados 18–25 do PRD da E5b):
- O1 (D22, D-E5b-5): nas 22 respondíveis do *oracle*, `agent` 19 `correct`, `flat_dated` 22, `succession` 15; meta (a) atingida (1 `other_version` em 12 de valor atual), (b) não atingida; desvio aceito pelo responsável.
- Causas dos 3 erros do `agent`, conferidas à mão: 2 de leitura (parou no `head` em pergunta de valor anterior, sem seguir `previous`; calculou o valor antigo pelo atual) e 1 de memória (`title` sem o valor do `excerpt`: a `consolidation` não ligou “6 meses” a “9 meses”).
- Reconhecimento depois do ensaio (14/12/2026, scripts descartáveis, US$ 0,76): histórico visível na leitura e o valor no `title` levaram o `agent` a 21 de 22 nos mesmos bancos e a 11 de 11 em 11 perguntas (8 inéditas), empatando com a `flat_dated`.
- O5: US$ 0,00044 por `event`; US$ 0,00464 por chamada de `consolidation` (43% do custo); US$ 0,0215 por pergunta; por resposta `succession` 0,0027, `agent` 0,0053, `flat_dated` 0,0031.
- A `flat_dated` está no teto no *oracle* (2 sessões, ≈ 14 `head`s): a meta (b) não mede o ganho da árvore numa base grande.
- Juiz Haiku: 0 divergências em `correct`; erra a abstenção com premissa falsa (`2133c1b5_abs`).
- Rodar o `eval` num *shell* com `USERPROFILE` definido (o SDK da Anthropic chama `Path.home()`).

**Desvios da E5b em relação a este PRD** (14/12/2026):
- D19 (D-E5b-1): US$ 0,80 → 0,85 para o ensaio de 26 perguntas; gasto US$ 0,7070 e 284 chamadas.
- `eval`: condições `succession`, `agent` e `flat_dated` (a `flat` sem datas saiu); juiz contra a resposta esperada, sem diagnóstico da `surface`; `llm.py` ganhou `complete_with_tools`.
- Servidor MCP: as descrições das ferramentas de leitura foram para `READ_TOOL_DESCRIPTIONS` (uma fonte só para o servidor e o agente), sem mudança de comportamento.
- Duração: ≈ 1 dia de calendário (estimado 3 d).

**Resultado e lições da E4 para a E5b** (13/12/2026; achados 1–20 do PRD da E4):
- `llm-memory serve` (MCP por stdio, SDK `mcp` 2.x) com `list_heads`, `open_memory`, `open_event` e `ingest_event`; ensaio real: um cliente MCP registrou 2 `event`s e leu o histórico (Curitiba → Florianópolis) por `previous`, sem escrita na leitura; ≤ US$ 0,0103.
- D17: a lista de `title`s chega a 40 mil *tokens* com ≈ 1.600 `head`s (90 caracteres por `head` em JSON), não 3.000; `list_heads` com 5.000 `head`s em 8–16 ms (RNF-05). Filtro decidido na E5b, com uma base maior.
- `ingest_event` devolve `memory_ids` na ordem de criação, sem dizer qual virou `head` nem *tokens*/custo; o agente acha o `head` por `list_heads` e `previous` (achado 18 do PRD da E4).
- Recusa da regra 4 da `consolidation` deixa `pending` também pelo MCP; não há ferramenta MCP de `consolidate` (D-E4-5): resolve-se com `llm-memory consolidate`.
- A E5b mede um agente lendo pela memória (O1, D22) sobre estas ferramentas e as `instructions` do servidor.

**Desvios da E4 em relação a este PRD** (13/12/2026):
- RF-24 e §11: `open_event` devolve as `siblings` como `id` e `title` (ponteiros, D6), não só `title`s; `received_at` não sai (D10). `open_memory` traz também `state` (`head`/`depths`) e `consolidated`.
- D25: além das `isolated`, as `memory` `merged` ficam fora de alcance da leitura (D-E4-4); `open_memory` recusa com o motivo.
- D21: o `serve` não consolida ao iniciar (D-E4-5); sem credencial, inicia e só `ingest_event` falha.
- Dependência nova `mcp>=2.3,<3` (17 pacotes) (D-E4-1); resultados tipados (`TypedDict`) para o SDK gerar `structuredContent`.
- CLI: `serve` real; o código 2 passa a significar só “sem subcomando” (`EXIT_NO_COMMAND`).
- Duração: ≈ 1 dia de calendário (estimado 2 d); custo real ≤ US$ 0,0103 (orçamento US$ 0,25, D-E4-2 (D19)).

**Resultado e lições da E3 para a E4 e a E5b** (13/12/2026; achados 10–25 do PRD da E3):
- `consolidation` real nas 20 perguntas da E5a: 10 `merge`, 20 `supersede`, 272 `new_root`; **0 de 30** decisões erradas, conferidas à mão (E5a: 1 de 28); `succession` 17 `current` (E5a: 16); `flat` 12 `current`, 4 `wrong`.
- `branch` e `late_event` só aparecem em cenários sintéticos (árvores do LongMemEval com 1 nível): medir na E5b.
- O *prompt* precisa dizer que detalhe de um `head` que continua verdadeiro é `new_root` (achados 10 e 16 do PRD da E3); sem isso, o Sonnet supera `head`s ainda verdadeiros.
- A chamada 1 leva todos os `head`s consolidados e os `excerpts` crescem com os `merge`s: tamanho do contexto na E4 (D17, R3).
- O `title` novo às vezes perde o valor que mudou (fica só no `excerpt`): `open_memory` com `trigger`s (E4, RF-23) cobre.
- Custo (O5): US$ 0,0047 por chamada de `consolidation`, até 2 chamadas por `event`.

**Desvios da E3 em relação a este PRD** (13/12/2026):
- RNF-06: tabela `decisions` (imutável) no SQLite, gravada na mesma transação de cada resultado; esquema v2, sem migração: banco v1 recusado com pedido para recriar (D-E3-2, D-E3-3).
- RF-08 a RF-10: passos 1–3 em até 2 chamadas por `event` (D-E3-4); regras conferidas pelo código (§5.5 do PRD da E3).
- RF-07 e D9: o `ingest` consolida sempre, sem detectar “modificação explícita” (D-E3-6). D21: comando `consolidate`, sem agendador; consolidar ao iniciar o `serve` fica para a E4 (D-E3-7).
- Recusa ou erro do LLM deixa a `memory` `pending`, com código 6 (D-E3-8); credencial ausente sai com 1.
- `eval`: usa a `consolidation` nova (7 chamadas por pergunta); `minimal_consolidation.py` apagado (D-E3-9).
- Duração: ≈ 1 dia de calendário (estimado 3 d); custo real ≈ US$ 0,57 (orçamento US$ 1, D-E3-1 (D19)).

**Resultado e lições da E5a para a E3, a E4 e a E5b** (13/12/2026; achados 13–27 do PRD da E5a):
- Hipótese: nas 18 perguntas *knowledge update* do LongMemEval (*oracle cleaned*), a sucessão teve 16 `current` contra 11 da memória plana sem datas (0 × 7 `wrong`); os erros da plana são do leitor diante de dois valores. Amostra pequena: direção do efeito, não número fino (D22 continua na E5b).
- `consolidation`: com Sonnet 5.5 `effort` `low`, 28 `supersede`s, 20 certos, 5 que seriam `merge` (mesmo `title`), 2 refinamentos e 1 errado. A E3 precisa do `merge` (§10.2) e deve medir de novo os `supersede`s errados (R1).
- O LLM só devolve `id`s certos com `enum` no JSON Schema de cada chamada (achado 14); `_matches` do `llm.py` confere `enum` desde a E5a.
- Perguntas sobre o valor **anterior** (“onde eu guardava *inicialmente*…”) precisam do histórico: `open_memory` com `previous` (E4, RF-23).
- Custo (O5, medição inicial): US$ 0,00045 por `event` na extração (Haiku) e US$ 0,0043 por chamada de `consolidation` (Sonnet).
- Avaliação: o diagnóstico da `surface` pelo juiz não é confiável (12 apontados, 4 reais); a regra “lista os dois valores sem escolher = `wrong`” deixa casos limítrofes; ambos a rever antes da E5b, que também acrescenta a memória plana com datas e o `longmemeval_s`.
- `src/llm_memory/evaluation/minimal_consolidation.py` é descartável (D-E5a-2): a E3 o apaga ou substitui; o resto de `evaluation/` e o `llm-memory eval` ficam para a E5b.

**Desvios da E5a em relação a este PRD** (13/12/2026):
- Teste reduzido a pedido do responsável: 20 das 78 perguntas *knowledge update*, 2 condições, 6 chamadas por pergunta (o plano falava em “subconjunto”, sem número).
- `event` só com as falas do usuário (D-E5a-4; toda a evidência está nelas, achado 11).
- Comando novo `eval` na CLI (código 5 = teto de custo), além dos de RF-27; `AnthropicClient` com `effort` configurável; variável `LLM_MEMORY_CONSOLIDATION_MODEL`.
- Duração: ≈ 1 dia de calendário (estimado 2 d); custo real US$ 0,3559 (orçamento US$ 1, D-E5a-1 (D19)).

**Desvios da E2 em relação a este PRD** (13/12/2026):
- RF-01: o `text` do `event` é gravado com fim de linha `\n` e em NFC (D-E2-2); limite de 200.000 caracteres (D-E2-9).
- RF-04 e D20: até 2 novas tentativas por `event`, devolvendo todas as `memory`; a recusada depois disso é descartada; nenhuma válida → nada gravado, código 4 (D-E2-5).
- RF-07 fica para a E3 (D-E2-6).
- `event` e `head`s gravados numa única transação (`add_event_with_heads`, D-E2-1); o `check` passa a 9 `code`s (`event_without_trigger`).
- Primeira dependência de execução: SDK `anthropic` (D-E2-3); credencial também lida do `.env` da raiz pelo `ingest` (variante do responsável); variável `LLM_MEMORY_EXTRACTION_MODEL` (D-E2-8); `effort` `low` (achado 10 da E2).
- `title` em primeira pessoa sem nome usa “The user” (*M2.1*, refino do D1).
- Sem README: apagado pelo responsável e fora do planejamento.
- Duração: ≈ 1 dia de calendário; custo real ≈ US$ 0,014 (orçamento US$ 2, D19).

**Desvios da E1 em relação a este PRD** (aprovados com o PRD da E1 em 13/12/2026; o texto das seções citadas é reescrito no encerramento da E1):
- *13/12/2026, M1.8:* os `head`s vão para a tabela `heads` do SQLite e cada gravação é uma transação (D-E1-16): os itens abaixo sobre `pending_exits`, `pending_creates`, `recover(full_scan=True)`, nomes de arquivo, `collides_with` e o limite de 120 caracteres ficam sem efeito; sem `collides_with` nem `rename` (D-E1-17, RF-06, RF-12, D13); sem consolidação na leitura e sem `linked_by = read` (D-E1-19, RF-13, RF-14, RF-21, D9); o `check` verifica 8 problemas (§5.0 do PRD da E1).
- §12.2 e §12.3: a saída da `surface` grava um registro de intenção (`pending_exits`) na mesma transação que insere a `memory` no SQLite, e o `recovery` termina só o que está registrado, sem varrer os `head`s; a regra “apagar todo `.md` cujo `id` está no SQLite” vira a varredura opcional `recover(full_scan=True)` (D-E1-1; achado 17 da E1: a ordem atual perde a ligação `previous`).
- §9.3: tabelas novas `memory_ids` (alocador único de `id`s, D-E1-3), `pending_creates` (criação de `head` com registro de intenção, D-E1-9) e `pending_exits`; coluna nova `memories.merged_into` (D-E1-10); o `head` ganha os campos opcionais `linked_by` e `collides_with` (D-E1-5).
- §10.2: no `merge`, a `memory` nova vai para `memories` com `merged_into`, seus `trigger`s são copiados para o `head` de destino, e o `.md` dela é apagado como terceira saída da `surface` (D-E1-10).
- RF-28: o `check` verifica 17 problemas, não 3 (§5.9 do PRD da E1).
- `LLM_MEMORY_HOME` limitada a 120 caracteres (D-E1-4).
- RF-16 (“nome do arquivo = `title`”): o nome é o `title` em minúsculas, com espaço trocado por `-`, caracteres proibidos por `_` e corte em 100 unidades UTF-16; o `title` exato fica no arquivo (D-E1-4, D-E1-13).

**Desvios da E0 em relação a este PRD:**
- Toda a saída da CLI é em inglês (D-E0-7, decidida pelo responsável); o PRD mãe não fixava o idioma.
- `config.load()` acha a raiz do repositório pelo primeiro ancestral com `pyproject.toml` e falha com erro claro se não achar (numa instalação fora do clone, a CLI sai com código 1); o PRD mãe não dizia como a raiz seria descoberta (§9.2).
- Python gerenciado pelo `uv` (3.13 em `.python-version`; suíte também em 3.12), em vez do Python da Microsoft Store (D-E0-1).
- Duração: ≈ 1 dia, como estimado.

## 14. Riscos e mitigação

| ID | Risco | Prob. | Impacto | Mitigação |
|---|---|---|---|---|
| R1 | A `consolidation` liga `memory` erradas (M5) | Média | Alto | `linked_by` para auditoria; testes por resultado; medição na E5 |
| R2 | Custo de API acima do esperado | Média | Médio | Cliente falso nos testes; orçamento decidido (D19); custo medido (O5) |
| R3 | A lista de `title`s cresce além do que cabe no contexto | Média | Médio | Medir na E4; filtro só se necessário (D17) |
| R4 | Queda entre gravar no SQLite e nos `.md` | Baixa | Alto | Ordem fixa (§12.2), `recovery`, testes de injeção de falha *E1 (D-E1-16):* coberto pela transação do SQLite. |
| R5 | Restrições de nome de arquivo do Windows (caracteres, maiúsculas, tamanho) | Alta | Médio | Normalização do nome que preserva a `collision` (RNF-04), testada na E1 ***Sem efeito** desde D-E1-16 (sem `.md`).* |
| R6 | O LLM parafraseia em vez de copiar os `excerpts` | Média | Médio | Verificação literal e nova tentativa (RF-04, D20) |
| R7 | As evidências M1, M2 e M5 vêm de preprints não revisados | Média | Baixo | Tratadas como indício; a E5 mede neste projeto |

## 15. Decisões

**Tomadas** (sessão de desenho de 09 a 11/12/2026)

| # | Decisão | Data | Efeito no PRD |
|---|---|---|---|
| D1 | `memory` = `title` (frase sujeito-verbo-objeto escrita pelo LLM, que se sustenta sozinha) + `trigger`s | 11/12/2026 | RF-02, §9.3 |
| D2 | `trigger` = lista de trechos literais do `event` escolhidos pelo LLM, conferidos pelo código; podem estar espalhados pelo texto | 11/12/2026 | RF-03, RF-04 |
| D3 | O `event` é guardado completo e sempre ligado às suas `memory` | 11/12/2026 | RF-01, §9.3 |
| D4 | Um único tipo de ligação; o sentido dá o significado: `event` ⇅ `memory`, `memory` → `previous` | 11/12/2026 | §9.3 |
| D5 | As `memory` formam árvores: no máximo uma `previous`, vários sucessores; `head`s são as folhas | 11/12/2026 | §9.3, RF-11 |
| D6 | Cada nó entrega só a si mesmo e seus ponteiros; leitura um salto por vez. **Alterado pelo responsável em 14/12/2026 (D-E6-2):** a `memory` aberta entrega também o `title` da `previous` e os seus `event`s (modelo de *skill*); continua sem os outros sucessores da `previous` (RF-26) | 11/12/2026 | RF-22–RF-26, O3 |
| D7 | Leitura como descoberta de *skills*: o LLM lê os `title`s e escolhe; sem *embeddings* | 11/12/2026 | §3, §11 |
| D8 | `head`s em `.md` (nome do arquivo = `title`, `title` também no arquivo); `superseded`, `isolated`, `event`s e `trigger`s no SQLite; migrar tudo ao SQLite pode vir depois | 11/12/2026 | RF-16, RF-17 **Alterada pelo responsável em 13/12/2026:** `head`s numa tabela `heads` do SQLite, sem `.md` (D-E1-16). |
| D9 | `consolidation` na `ingestion` (modificação explícita), periódica e na leitura | 11/12/2026 | RF-07, RF-13, RF-21 **Alterada pelo responsável em 13/12/2026:** sem consolidação na leitura (D-E1-19). |
| D10 | Antigo e novo são relações entre `memory`, não datas; datas são só metadados | 11/12/2026 | RF-01, §10 |
| D11 | `late event` (corresponde a uma `memory` antiga que já existe) vai `isolated` para as `depths` | 11/12/2026 | §10.2 |
| D12 | `merge` quando duas `memory` tratam da mesma coisa, com título igual ou não; o `head` mantém `id` e `title`; os `event`s ficam separados | 11/12/2026 | §10.2, `triggers` |
| D13 | `collision` de títulos é sinal de confluência; `title coincidence` leva a renomear uma das duas | 11/12/2026 | RF-06, RF-12 **Alterada pelo responsável em 13/12/2026:** `collision` é só `title` igual, achado por consulta; sem renomeação (D-E1-17). |
| D14 | Termos, ferramentas, campos e `title`s em inglês | 11/12/2026 | RNF-07 |
| D15 | Uso local, um processo; ninguém edita os arquivos à mão | 11/12/2026 | §3, RNF-01 |
| D16 | Python; servidor MCP local + API da Anthropic; projeto independente da metodologia de gestão, na pasta `gestao-projetos/memoria-llm` | 11/12/2026 | §6, §9.2 |
| D18 | Modelos configuráveis; padrão Claude Haiku 5.5 (`claude-haiku-5-5`) para extrair `trigger`s e escrever `title`s, Claude Sonnet 5.5 (`claude-sonnet-5-5`) para a `consolidation`. Proposta original (Sonnet 5.5 nas duas) **decidida em 11/12/2026 com a variante do responsável**. **Alterado pelo responsável em 18/12/2026:** padrão Haiku 5.5 também na `consolidation` (`DEFAULT_CONSOLIDATION_MODEL`); base: na E11, com a `consolidation` em Haiku, memória 39 de 43 contra `rag` 33 (PRD da E11, §2.4); a comparação Haiku × Sonnet na `consolidation` não foi medida (rodada em Sonnet não feita, D-E11-12). `LLM_MEMORY_CONSOLIDATION_MODEL` continua escolhendo outro modelo | 11/12/2026 | §6, E2, E3 |
| D23 | Sem remoto e sem CI por ora; a suíte roda localmente no Windows. **Decidido em 11/12/2026** (responsável confirmou a proposta) | 11/12/2026 | E0, RNF-01 |
| D24 | Ambiente com `uv`, `ruff` (lint e formatação), `pytest` e Python 3.12 ou superior. **Decidido em 11/12/2026** (responsável confirmou a proposta) | 11/12/2026 | E0 |

**Em aberto**

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D17 | Como filtrar a lista de `title`s quando ela crescer? | E5b | **Decidido para a E4 em 13/12/2026 (D-E4-3): sem filtro**; 40 mil *tokens* ≈ 1.600 `head`s (achado 3 do PRD da E4); decisão do filtro na E5b. **Decidido para a E5b em 14/12/2026 (D-E5b-6): sem filtro**; risco R3 continua aberto. **Proposta**: medir tokens e tempo na E4; filtro só acima de 3.000 `head`s ou 40 mil tokens **Fechado na E5b em 14/12/2026 (D-E5b-6):** sem filtro; limite ≈ 120 a 220 `event`s por banco (7,2 `head`s por `event`); reabrir quando uma base real se aproximar. |
| D19 | Qual o orçamento de custo real de API para ensaios e avaliação? | E2 | **Decidido para a E2 em 13/12/2026 (D-E2-4): US$ 2**; E5a e E5b decidem o seu (E5a: **decidido em 13/12/2026, D-E5a-1: US$ 1; gasto US$ 0,3559**; E3: **decidido em 13/12/2026, D-E3-1: US$ 1**; E4: **decidido em 13/12/2026, D-E4-2: US$ 0,25**; E5b: **decidido em 14/12/2026, D-E5b-1: US$ 0,80; alterado no mesmo dia para US$ 0,85, ≈ 300 chamadas**). **Proposta**: o responsável define um valor na MN.1 da E2; nenhum gasto antes disso E6: **decidido em 14/12/2026, D-E6-1: M6.1 US$ 0,7603 aceito e US$ 0,90 no ensaio**. |
| D20 | Quantas novas tentativas quando um `excerpt` não é literal? | E2 | **Decidido em 13/12/2026 (D-E2-5)** (responsável confirmou a proposta). **Proposta**: 2; depois, a `memory` não é criada e o caso é registrado |
| D21 | Como a `consolidation` periódica é disparada? | E3 | **Implementado na E3 (13/12/2026).** **Decidido em 13/12/2026 (D-E3-7)** (responsável confirmou a proposta, sem a parte do `serve`, que fica para a E4). **E4 (D-E4-5, 13/12/2026):** o `serve` não consolida ao iniciar. **Proposta**: comando `consolidate` na CLI e ao iniciar o servidor MCP; sem agendador |
| D22 | Qual a meta numérica do O1? | E5 | **Decidido em 14/12/2026 (D-E5b-5)**, antes do ensaio: nas 22 respondíveis do ensaio, `agent` com no máximo 1 resposta da outra versão nas 12 de valor atual e pelo menos tantos `correct` quanto `flat_dated`. **Proposta**: definir depois de medir a alternativa simples na MN.1 da E5 **Resultado (14/12/2026):** (a) atingida (1 `other_version` em 12); (b) não atingida (`agent` 19 × `flat_dated` 22); desvio aceito pelo responsável. **E6 (D-E6-9, decidido em 14/12/2026):** nas 10 perguntas com distratores, `agent` com no máximo 1 `other_version`, `correct` ≥ `flat_dated` e ≥ 3 de 4 nas de valor anterior. |
| D25 | As `memory` `isolated` precisam de alguma ferramenta de acesso? | E4 | **Mantido na E5b em 14/12/2026 (D-E5b-7)**; **Decidido em 13/12/2026 (D-E4-4)** (responsável confirmou a proposta; `merged` também fora de alcance da leitura). **Proposta**: não por ora, coerente com ficarem abaixo de tudo; reavaliar na E5 **Fechado na E5b em 14/12/2026 (D-E5b-7):** sem ferramenta para `isolated` e `merged`. |

## 16. Referências

- Metodologia de gestão (projeto separado): `../metodologia_memoria_projetos/00_README.md`.
- Graphiti / Zep: <https://github.com/getzep/graphiti>.
- Mem0: <https://www.arxiv.org/pdf/2504.19413>.
- *Supersede*: <https://arxiv.org/pdf/2606.27472>.
- *When Retrieval Is Not Enough*: <https://arxiv.org/html/2610.36308v1>.
- *Memory of Memory*: <https://arxiv.org/pdf/2609.25054>.
- *Agent Zero Memory*: <https://arxiv.org/pdf/2608.29606>.
- Kuzu arquivado: <https://www.theregister.com/2025/10/14/kuzudb_abandoned/>.
- pgvector 0.8.0 (alternativa descartada): <https://www.postgresql.org/about/news/pgvector-0.8.0-released-2952/>.
