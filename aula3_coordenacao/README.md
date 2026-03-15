# aula3 — Padrões de Coordenação e Fluxos de Orquestração

Este Learning Block é **conceitual/arquitetural** — não possui código executável.

O conteúdo é apresentado através de:
- Diagramas comparativos dos padrões (Sequential, Parallel, Supervisor-Worker, Network/Swarm)
- Adaptive Agent Network e delegação por expertise
- Human-in-the-Loop: pontos de intervenção sem gargalo
- Árvore de decisão para seleção de padrões

## Padrões cobertos

| Padrão | Controle | Complexidade | Caso de uso |
|--------|----------|-------------|-------------|
| Sequential | Alto | Baixa | Pipelines com dependência de dados |
| Parallel | Médio | Média | Tasks independentes, fan-out/fan-in |
| Supervisor-Worker | Alto | Média | Delegação dinâmica, triagem |
| Network/Swarm | Baixo | Alta | Exploração, brainstorming |
| Adaptive Agent Network | Variável | Alta | Delegação por expertise |
| Human-in-the-Loop | Máximo | Variável | Aprovações, escalonamento |
