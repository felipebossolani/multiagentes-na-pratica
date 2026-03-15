# Arquiteturas de Orquestração em Sistemas Multi-Agente

**Curso — AI Engineering para Sistemas Multi-Agentes**

**Expert:** Felipe Bossolani

---

## Sobre o curso

Curso de 6h (6 Learning Blocks) focado em projetar e avaliar arquiteturas de orquestração para sistemas multi-agente. Cobre papéis de agentes, padrões de coordenação, comunicação estruturada, gestão de estado e arquiteturas enterprise.

## Pré-requisitos

- Python 3.10+ (usa type hints modernos como `dict[str, Any]`)
- Conceitos básicos de LLMs e agentes de IA

## Setup

```bash
pip install -r requirements.txt
```

## Estrutura do repositório

```
arquiteturas-orquestracao/
├── aula1_visao_geral/              # Conceitual — sem código executável
│   └── README.md
├── aula2_papeis/                   # Papéis, Matriz RACI, anti-padrões
│   ├── 01_agent_roles.py         # Definição de papéis com Pydantic
│   ├── 02_raci_matrix.py         # Matriz RACI computável para agentes
│   └── 03_anti_patterns.py       # Detector de anti-padrões em times
├── aula3_coordenacao/              # Conceitual — sem código executável
│   └── README.md
├── aula4_comunicacao/              # Handoffs, contratos, rastreabilidade
│   ├── 01_handoff_contract.py    # Contratos Pydantic tipados
│   ├── 02_message_envelope.py    # Envelope com correlation_id e metadata
│   ├── 03_context_budget.py      # Calculadora de budget de contexto
│   └── 04_trace_viewer.py        # Visualizador de trace end-to-end
├── aula5_estado/                   # Estado, checkpoint, idempotência
│   ├── 01_state_local_global.py  # Padrões de estado local vs global
│   ├── 02_checkpoint_manager.py  # Save/load com recovery após falha
│   ├── 03_idempotency.py         # Deduplicação de ações com efeito colateral
│   └── 04_topology_simulator.py  # Simulador hub-spoke vs mesh vs hierárquica
├── aula6_referencia/               # Conceitual — sem código executável
│   └── README.md
├── requirements.txt
└── .gitignore
```

## Cenário narrativo: Sistema de Atendimento Inteligente (SAI)

Todos os exemplos de código usam o mesmo cenário: uma empresa que precisa orquestrar múltiplos agentes para atendimento ao cliente.

**Agentes do SAI:**

| Agente | Papel | Responsabilidade |
|--------|-------|-----------------|
| Triador | Classificação | Categoriza tickets por tipo e urgência |
| Especialista Técnico | Diagnóstico | Resolve problemas técnicos com base na KB |
| Especialista Comercial | Negociação | Trata questões de vendas, pricing e contratos |
| Redator de Resposta | Comunicação | Gera a resposta final para o cliente |
| Supervisor | Coordenação | Monitora, escalona e arbitra conflitos |

## Execução

Cada arquivo é independente e auto-executável. Rode da raiz do repositório:

```bash
# aula2 — Papéis de agentes e modelagem de responsabilidades
python aula2_papeis/01_agent_roles.py
python aula2_papeis/02_raci_matrix.py
python aula2_papeis/03_anti_patterns.py

# aula4 — Comunicação entre agentes: handoffs, contratos e contexto
python aula4_comunicacao/01_handoff_contract.py
python aula4_comunicacao/02_message_envelope.py
python aula4_comunicacao/03_context_budget.py
python aula4_comunicacao/04_trace_viewer.py

# aula5 — Estado em sistemas multi-agente e topologias
python aula5_estado/01_state_local_global.py
python aula5_estado/02_checkpoint_manager.py
python aula5_estado/03_idempotency.py
python aula5_estado/04_topology_simulator.py
```

## Learning Blocks

| aula | Tema | Código? |
|----|------|---------|
| aula1 | Visão geral de sistemas multi-agente | Diagramas |
| aula2 | Papéis de agentes e modelagem de responsabilidades | ✅ 3 scripts |
| aula3 | Padrões de coordenação e fluxos de orquestração | Diagramas |
| aula4 | Comunicação entre agentes: handoffs, contratos e contexto | ✅ 4 scripts |
| aula5 | Estado em sistemas multi-agente e topologias | ✅ 4 scripts |
| aula6 | Arquitetura de referência: do desenho ao projeto final | Diagramas |
