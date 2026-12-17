# WORKLOG da E11 — Comparação com o RAG híbrido

Entradas da E11, da mais recente para a mais antiga.

---

## 17/12/2026 — E11: PRD v1.0 aprovado (M11.1 em andamento)

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): PRD da rag-comparacao aprovado`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (inteiro, escrito nesta sessão), `.env` (só a presença das chaves, sem ler valores), `git check-ignore` do `.env`.

Custo real: nenhum até aqui; o download do conjunto é gratuito.

O responsável: “aprovado, não tenho o caminho do datase e a api já está no .env”.

| Item | Registro |
|---|---|
| Aprovação | PRD v1.0 aprovado; D-E11-1 a D-E11-11 decididas com as propostas; D-E11-12 já decidida (“primeiro vem o teste com haiku”) |
| Desvio do roteiro | A skill aprova o PRD junto da M11.1; aqui a M11.1 pede medições com dados que ainda não existiam, então fica `[ ]` até serem feitas e só ela abre o código de produção (M11.2) |
| Orçamento | D-E11-8 aceita com a aprovação (rodada 1 ≤ US$ 12); a rodada 2 exige autorização própria. Aprovação lida como cobrindo o orçamento: confirmar se não for essa a intenção |
| Chave | `OPENROUTER_API_KEY` presente no `.env`, ignorado pelo git; valor não lido |
| Conjunto | Sem caminho informado: `longmemeval_m_cleaned.json` (2,74 GB, Hugging Face) baixado em `gestao-projetos/dados_longmemeval/`, fora do repositório |
| Próximo passo | M11.1: SHA-256, chunks e *tokens* por pergunta, lista das 50, ensaio de *embeddings* (≤ US$ 0,05) |

---

## 17/12/2026 — E11: PRD da comparação com o RAG híbrido (rascunho)

**Branch:** `e11/rag-comparacao`, criada a partir de `feat/memoria-llm`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md`, `references/modelo-prd-etapa.md`, `references/modelo-worklog.md` §1 e §6), `PRD-E9-escala.md` (cabeçalho e §1), `PRD_memoria-llm.md` (cabeçalho, §13.4), `WORKLOG.md` (entradas mais recentes), `evaluation/answer.py`, `evaluation/dataset.py`, `evaluation/run.py` (nomes), `cli.py` (opções do `eval`), `ia-lab/rag/rag_organizado.ipynb` (seções 3, 6, 7, 9, 11, 12.3, 13).

Nenhum custo real: só leitura de documentos e do notebook.

O responsável: “quero implementar outro teste adicionando o rag ao benchmark e usando 50 perguntas. dúvidas da arquitetura, veja o referido notebook”.

| Item | Registro |
|---|---|
| Entregue | `docs/PRDs/PRD-E11-rag-comparacao.md` v0.1: objetivo, 10 achados sem custo, especificação, milestones M11.1 a M11.5, D-E11-1 a D-E11-9 com proposta |
| Notebook | A 12.3 tem BM25 + densa + RRF 2:1 + 1ª regressão + Haiku top-50 + 2ª regressão; “sem *rerank*” ficou como D-E11-1 (proposta: parar no RRF) |
| Pendências | Aprovação do PRD; caminho do `longmemeval_m_cleaned.json` (não achado no disco); orçamento (D-E11-8, ≈ US$ 105 a 120, acima do limite de ≈ US$ 1 de antes); `OPENROUTER_API_KEY` |
| Próximo passo | Depois da aprovação: M11.1 (reconhecimento) |

---
