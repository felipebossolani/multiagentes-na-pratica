# TESTES.md — Script de Testes do Repositório

## Curso: Arquiteturas de Orquestração em Sistemas Multi-Agente
## Repositório: arquiteturas-orquestracao/

Este documento descreve todos os testes que devem ser executados antes de considerar o repositório pronto para uso nas aulas. Cada teste inclui o comando, o que observar no output, e critérios de aprovação.

---

## Pré-requisitos

```bash
# 1. Python 3.10+ (obrigatório)
python3 --version
# Esperado: Python 3.10.x ou superior

# 2. Criar e ativar venv
python3 -m venv .venv
source .venv/bin/activate   # macOS/Linux
# .venv\Scripts\activate    # Windows

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Verificar imports
python3 -c "import pydantic; import rich; print(f'pydantic={pydantic.__version__} rich={rich.__version__}')"
# Esperado: pydantic=2.x.x rich=13.x.x (sem erros)
```

---

## aula2 — Papéis de Agentes

### Teste 2.1: Definição de papéis (01_agent_roles.py)

```bash
python3 aula2_papeis/01_agent_roles.py
```

**O que observar:**
- Tabela com os 5 agentes do SAI é exibida (Triador, Esp. Técnico, Esp. Comercial, Redator, Supervisor)
- Cada agente mostra: nome, padrão clássico, autonomia, número de tools
- Nenhum agente tem mais de 3 tools
- Apenas o Supervisor tem autonomia "alta"
- Validação Pydantic: simulação de campo obrigatório faltando gera erro claro (ValidationError)

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] Tabela rica (rich) renderiza corretamente no terminal
- [ ] 5 agentes listados com dados completos
- [ ] Enums (PadraoClassico, NivelAutonomia) funcionam como esperado
- [ ] Validação de erro é demonstrada no output

---

### Teste 2.2: Matriz RACI (02_raci_matrix.py)

```bash
python3 aula2_papeis/02_raci_matrix.py
```

**O que observar:**
- Matriz RACI formatada com cores (R verde, A laranja, C azul, I cinza)
- 6 tarefas × 5 agentes preenchidos
- Validação de regras: cada tarefa tem exatamente 1 R e 1 A
- Simulação de violação: 2 Rs na mesma tarefa gera alerta claro
- Mensagem de violação indica quais agentes conflitam

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] Matriz com cores renderiza corretamente
- [ ] Validação aprovada para a configuração correta (6/6 OK)
- [ ] Violação simulada é detectada e reportada com agentes nomeados
- [ ] Células R+A (Supervisor em Validar e Escalonar) renderizam corretamente

---

### Teste 2.3: Detector de anti-padrões (03_anti_patterns.py)

```bash
python3 aula2_papeis/03_anti_patterns.py
```

**O que observar:**
- Análise do "Time Problemático": detecta 4 anti-padrões com severidade
- Anti-padrão 1: Agente Faz-Tudo (8+ tools ou 5+ responsabilidades)
- Anti-padrão 2: Papéis Redundantes (overlap > 80%)
- Anti-padrão 3: Responsabilidade Difusa (2+ Rs na RACI)
- Anti-padrão 4: Supervisor Executando (tools de execução no Supervisor)
- Cada anti-padrão mostra severidade (CRÍTICO/AVISO) e sugestão de fix
- Análise do "Time Corrigido": 0 anti-padrões, score de saúde alto

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] Time Problemático: 4 anti-padrões detectados
- [ ] Time Corrigido: 0 anti-padrões
- [ ] Severidades corretas (CRÍTICO para Faz-Tudo e Difusa, AVISO para Redundantes e Supervisor)
- [ ] Score de saúde visível e coerente (baixo no problemático, alto no corrigido)

---

## aula4 — Comunicação entre Agentes

### Teste 4.1: Contratos de handoff (01_handoff_contract.py)

```bash
python3 aula4_comunicacao/01_handoff_contract.py
```

**O que observar:**
- Definição dos contratos: TriagemResult, DiagnosticoResult, RedacaoResult
- Handoff válido Triador → Especialista: validação aprovada, dados exibidos
- Handoff inválido: campo obrigatório faltando gera ValidationError ANTES de executar
- Pipeline completo simulado: 4 handoffs encadeados (Triador → Esp. Técnico → Redator → Supervisor)
- Cada handoff mostra os dados sendo passados

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] Handoff válido: exibe categoria, urgência, confiança
- [ ] Handoff inválido: ValidationError clara com nome do campo
- [ ] Pipeline completo: 4 handoffs executam em sequência
- [ ] Contratos usam Field com ge/le para validação de ranges (urgência 1-5, confiança 0-1)

---

### Teste 4.2: Message Envelope (02_message_envelope.py)

```bash
python3 aula4_comunicacao/02_message_envelope.py
```

**O que observar:**
- MessageEnvelope genérico aceita qualquer BaseModel como payload
- Quatro envelopes criados para o pipeline SAI
- correlation_id é o MESMO em todos os 4 envelopes (rastreabilidade)
- Trace acumulado: hop number incrementa, tokens e latência acumulam
- Relatório final: total de hops, tokens totais, latência total, custo estimado

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] correlation_id consistente nos 4 envelopes (verificar visualmente que é o mesmo UUID)
- [ ] Hop number: 1, 2, 3, 4 — incrementa corretamente
- [ ] Tokens acumulados crescem a cada hop
- [ ] Relatório final com métricas consolidadas

---

### Teste 4.3: Context Budget (03_context_budget.py)

```bash
python3 aula4_comunicacao/03_context_budget.py
```

**O que observar:**
- Tabela de budget por agente: system prompt, input handoff, reserva output, total
- Total do pipeline em tokens e custo estimado por ticket
- Simulação de estouro: um agente recebe mais contexto que o budget permite
- Recomendações de corte quando budget é excedido (resumir mensagem, remover histórico)

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] Tabela com 4+ agentes, cada um com budget detalhado
- [ ] Total do pipeline calculado corretamente (soma dos totais)
- [ ] Custo por ticket estimado
- [ ] Simulação de estouro detecta o excesso e sugere cortes específicos
- [ ] Recomendações fazem sentido (economia estimada em tokens)

---

### Teste 4.4: Trace Viewer (04_trace_viewer.py)

```bash
python3 aula4_comunicacao/04_trace_viewer.py
```

**O que observar:**
- Timeline visual do pipeline: cada hop com timestamp, agente, status, tokens, latência
- Pipeline com sucesso: todos os hops ✅, resumo final com métricas
- Simulação de falha: um hop falha, trace mostra onde e por quê
- Redirecionamento: Supervisor redireciona para outro Especialista após falha
- Pipeline com falha completa com hops extras, trace mostra rota alternativa

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] Timeline com timestamps incrementais coerentes
- [ ] Pipeline sucesso: 4 hops, todos verdes
- [ ] Pipeline com falha: hop vermelho identificado com razão
- [ ] Redirecionamento visível no trace
- [ ] Resumo final: hops totais, tokens, latência, custo, status

---

## aula5 — Estado e Topologias

### Teste 5.1: Estado local vs global (01_state_local_global.py)

```bash
python3 aula5_estado/01_state_local_global.py
```

**O que observar:**
- EstadoGlobal exibido como tabela: 6-7 campos (ticket_id, status, categoria, urgência, agente_atual, confiança)
- EstadoLocal por agente: painéis separados com detalhes de execução (tokens, docs consultados, etc.)
- Contagem de tokens: global (~200), locais (~500-600 cada)
- Anti-padrão demonstrado: tudo no global (15+ campos) — tabela mostra campos que deveriam ser locais
- Comparação visual entre as duas abordagens

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] Estado global com poucos campos (~6)
- [ ] Estados locais com detalhes ricos por agente
- [ ] Anti-padrão visualmente claro: global inchado vs global mínimo
- [ ] Separação global/local coerente (dados de coordenação vs dados de execução)

---

### Teste 5.2: Checkpoint Manager (02_checkpoint_manager.py)

```bash
python3 aula5_estado/02_checkpoint_manager.py
```

**O que observar:**
- Execução 1: pipeline roda até falha simulada (timeout). Checkpoint salvo em JSON.
- Tabela de status: etapas concluídas (✅), etapa que falhou (❌), etapas pendentes (⬜)
- Arquivo de checkpoint criado em disco (JSON legível)
- Execução 2 (recovery): checkpoint carregado, etapas concluídas são puladas (⏭️)
- Apenas etapas pendentes executam no recovery
- Pipeline completo ao final, checkpoint limpo

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] Falha simulada é detectada e checkpoint é salvo
- [ ] Tabela de status correta após falha
- [ ] Recovery pula etapas já concluídas (verificar output ⏭️)
- [ ] Pipeline completa no recovery
- [ ] Comparação final: etapas reexecutadas com vs sem checkpoint
- [ ] Arquivo de checkpoint é criado e removido corretamente (verificar que não fica lixo)

---

### Teste 5.3: Idempotência (03_idempotency.py)

```bash
python3 aula5_estado/03_idempotency.py
```

**O que observar:**
- Cenário SEM idempotência: 3 tentativas → 3 emails enviados (❌)
- Cenário COM idempotência: 3 tentativas → 1 email + 2 skips (✅)
- Log de idempotência: chave gerada, EXECUTOU no primeiro, SKIP nos seguintes
- IdempotencyStore: chave, resultado, contagem de acessos
- Guia de classificação: quais ações precisam de idempotência (efeito colateral) vs não precisam (leitura/computação)

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] Sem proteção: 3 execuções efetivas (demonstra o problema)
- [ ] Com proteção: 1 execução + 2 skips (demonstra a solução)
- [ ] Chave de idempotência é hash consistente (mesmo input → mesma chave)
- [ ] Log mostra EXECUTOU vs SKIP claramente
- [ ] Guia de classificação presente e coerente

---

### Teste 5.4: Simulador de topologias (04_topology_simulator.py)

```bash
python3 aula5_estado/04_topology_simulator.py
```

**O que observar:**
- Três topologias simuladas: Hub-and-Spoke, Mesh, Hierárquica
- Métricas por topologia: agentes, conexões únicas, mensagens, hops médios, latência, ponto único de falha
- Tabela comparativa final com as 3 topologias lado a lado
- Hub-and-Spoke: ponto único de falha = Sim
- Mesh: ponto único de falha = Não, mais conexões
- Hierárquica: mais agentes (coordenadores), falha parcial
- Guia de decisão: quando usar cada uma

**Critérios de aprovação:**
- [ ] Executa sem erro
- [ ] 3 topologias simuladas com métricas distintas
- [ ] Tabela comparativa renderiza corretamente
- [ ] Métricas fazem sentido (mesh tem mais conexões que hub, hierárquica tem mais agentes)
- [ ] Ponto único de falha correto por topologia
- [ ] Guia de decisão presente

---

## Teste global: execução completa

```bash
# Rodar todos os 11 arquivos em sequência
for f in aula2_papeis/*.py aula4_comunicacao/*.py aula5_estado/*.py; do
    echo "============================================"
    echo "EXECUTANDO: $f"
    echo "============================================"
    python3 "$f"
    echo ""
    echo "Status: $?"
    echo ""
done
```

**Critérios de aprovação:**
- [ ] Todos os 11 arquivos executam sem erro (exit code 0)
- [ ] Nenhum traceback não intencional
- [ ] Output de cada arquivo é autoexplicativo (alguém assistindo a aula entende o que aconteceu)
- [ ] Tabelas rich renderizam com cores no terminal (testar no iTerm2 com MesloLGS NF)

---

## Teste de ambiente: VS Code + terminal

Esses testes garantem que a experiência na gravação será fluida.

```bash
# 1. Abrir VS Code na raiz do repositório
code .

# 2. Verificar que o terminal integrado usa a venv
which python3
# Esperado: caminho dentro de .venv/

# 3. Verificar que os arquivos abrem com syntax highlighting Python
# Abrir aula2_papeis/01_agent_roles.py — verificar que classes e decorators estão coloridos

# 4. Testar tamanho da fonte no terminal
# Rich tables precisam de terminal com pelo menos 100 colunas
# Ajustar fonte se tabelas quebrarem linhas

# 5. Verificar que emojis renderizam (✅ ❌ ⏭️ 🔍 📊)
python3 -c "print('✅ ❌ ⏭️ 🔍 📊 💾 🔑 📨')"
# Esperado: todos os emojis visíveis, sem caixas vazias
```

**Critérios de aprovação:**
- [ ] VS Code abre sem erros
- [ ] Venv ativa no terminal integrado
- [ ] Syntax highlighting funciona
- [ ] Tabelas rich cabem na largura do terminal
- [ ] Emojis renderizam corretamente (MesloLGS NF suporta)

---

## Checklist final

| # | Teste | Status |
|---|-------|--------|
| 1 | Python 3.10+ instalado | ⬜ |
| 2 | venv criada e dependências instaladas | ⬜ |
| 3 | aula2 — 01_agent_roles.py | ⬜ |
| 4 | aula2 — 02_raci_matrix.py | ⬜ |
| 5 | aula2 — 03_anti_patterns.py | ⬜ |
| 6 | aula4 — 01_handoff_contract.py | ⬜ |
| 7 | aula4 — 02_message_envelope.py | ⬜ |
| 8 | aula4 — 03_context_budget.py | ⬜ |
| 9 | aula4 — 04_trace_viewer.py | ⬜ |
| 10 | aula5 — 01_state_local_global.py | ⬜ |
| 11 | aula5 — 02_checkpoint_manager.py | ⬜ |
| 12 | aula5 — 03_idempotency.py | ⬜ |
| 13 | aula5 — 04_topology_simulator.py | ⬜ |
| 14 | Execução global (11/11 exit code 0) | ⬜ |
| 15 | VS Code + terminal + emojis | ⬜ |

**Todos ⬜ → ✅ = repositório pronto para gravação.**