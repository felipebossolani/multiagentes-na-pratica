"""
aula5 — Estado em Sistemas Multi-Agente e Topologias
Arquivo 04: Simulador de Topologias de Comunicação

Cenário: Sistema de Atendimento Inteligente (SAI)
Simula as 3 topologias (hub-and-spoke, mesh, hierárquica)
e compara métricas de latência, resiliência e complexidade.

Execução: python aula5_estado/04_topology_simulator.py
"""

import random
import time
from enum import Enum

from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


# ============================================================
# 1. MODELOS
# ============================================================

class Topologia(str, Enum):
    HUB_AND_SPOKE = "Hub-and-Spoke"
    MESH = "Mesh"
    HIERÁRQUICA = "Hierárquica"


class NóAgente(BaseModel):
    """Um nó (agente) na topologia."""
    nome: str
    conexões: list[str] = Field(default_factory=list)
    mensagens_enviadas: int = 0
    mensagens_recebidas: int = 0
    ativo: bool = True


class SimulaçãoResult(BaseModel):
    """Resultado da simulação de uma topologia."""
    topologia: Topologia
    agentes: list[NóAgente]
    total_mensagens: int = 0
    hops_médios: float = 0.0
    ponto_único_falha: bool = False
    latência_simulada_ms: int = 0
    complexidade_conexões: int = 0
    sobrevive_falha_hub: bool = True


# ============================================================
# 2. SIMULADORES
# ============================================================

def simular_hub_and_spoke() -> SimulaçãoResult:
    """
    Hub-and-Spoke: Supervisor no centro, todos falam com ele.
    Agentes NÃO falam entre si diretamente.
    """
    agentes = [
        NóAgente(nome="Supervisor", conexões=["Triador", "Esp. Técnico", "Esp. Comercial", "Redator"]),
        NóAgente(nome="Triador", conexões=["Supervisor"]),
        NóAgente(nome="Esp. Técnico", conexões=["Supervisor"]),
        NóAgente(nome="Esp. Comercial", conexões=["Supervisor"]),
        NóAgente(nome="Redator", conexões=["Supervisor"]),
    ]

    # Simular fluxo: Triador → Supervisor → Esp.Técnico → Supervisor → Redator
    fluxo = [
        ("Triador", "Supervisor"),
        ("Supervisor", "Esp. Técnico"),
        ("Esp. Técnico", "Supervisor"),
        ("Supervisor", "Redator"),
        ("Redator", "Supervisor"),
    ]

    total_msgs = 0
    for origem, destino in fluxo:
        for a in agentes:
            if a.nome == origem:
                a.mensagens_enviadas += 1
            if a.nome == destino:
                a.mensagens_recebidas += 1
        total_msgs += 1

    total_conexões = sum(len(a.conexões) for a in agentes) // 2

    return SimulaçãoResult(
        topologia=Topologia.HUB_AND_SPOKE,
        agentes=agentes,
        total_mensagens=total_msgs,
        hops_médios=2.0,  # Sempre passa pelo hub
        ponto_único_falha=True,  # Se Supervisor cai, tudo para
        latência_simulada_ms=total_msgs * 50,  # 50ms por hop
        complexidade_conexões=total_conexões,
        sobrevive_falha_hub=False,
    )


def simular_mesh() -> SimulaçãoResult:
    """
    Mesh: Todos falam com todos diretamente.
    Sem ponto central. Máxima resiliência.
    """
    nomes = ["Triador", "Esp. Técnico", "Esp. Comercial", "Redator", "Supervisor"]
    agentes = []
    for nome in nomes:
        conexões = [n for n in nomes if n != nome]
        agentes.append(NóAgente(nome=nome, conexões=conexões))

    # Fluxo direto: Triador → Esp.Técnico → Redator
    fluxo = [
        ("Triador", "Esp. Técnico"),
        ("Esp. Técnico", "Redator"),
        ("Triador", "Supervisor"),  # Notificação paralela
    ]

    total_msgs = 0
    for origem, destino in fluxo:
        for a in agentes:
            if a.nome == origem:
                a.mensagens_enviadas += 1
            if a.nome == destino:
                a.mensagens_recebidas += 1
        total_msgs += 1

    total_conexões = len(nomes) * (len(nomes) - 1) // 2

    return SimulaçãoResult(
        topologia=Topologia.MESH,
        agentes=agentes,
        total_mensagens=total_msgs,
        hops_médios=1.0,  # Direto, sem intermediário
        ponto_único_falha=False,
        latência_simulada_ms=total_msgs * 50,
        complexidade_conexões=total_conexões,
        sobrevive_falha_hub=True,
    )


def simular_hierárquica() -> SimulaçãoResult:
    """
    Hierárquica: Supervisor → sub-supervisores → workers.
    Camadas de coordenação.
    """
    agentes = [
        NóAgente(nome="Supervisor", conexões=["Coord. Técnico", "Coord. Comercial"]),
        NóAgente(nome="Coord. Técnico", conexões=["Supervisor", "Esp. Técnico", "Redator Técnico"]),
        NóAgente(nome="Coord. Comercial", conexões=["Supervisor", "Esp. Comercial", "Redator Comercial"]),
        NóAgente(nome="Esp. Técnico", conexões=["Coord. Técnico"]),
        NóAgente(nome="Redator Técnico", conexões=["Coord. Técnico"]),
        NóAgente(nome="Esp. Comercial", conexões=["Coord. Comercial"]),
        NóAgente(nome="Redator Comercial", conexões=["Coord. Comercial"]),
    ]

    # Fluxo: Supervisor → Coord.Técnico → Esp.Técnico → Coord.Técnico → Redator
    fluxo = [
        ("Supervisor", "Coord. Técnico"),
        ("Coord. Técnico", "Esp. Técnico"),
        ("Esp. Técnico", "Coord. Técnico"),
        ("Coord. Técnico", "Redator Técnico"),
        ("Redator Técnico", "Coord. Técnico"),
        ("Coord. Técnico", "Supervisor"),
    ]

    total_msgs = 0
    for origem, destino in fluxo:
        for a in agentes:
            if a.nome == origem:
                a.mensagens_enviadas += 1
            if a.nome == destino:
                a.mensagens_recebidas += 1
        total_msgs += 1

    total_conexões = sum(len(a.conexões) for a in agentes) // 2

    return SimulaçãoResult(
        topologia=Topologia.HIERÁRQUICA,
        agentes=agentes,
        total_mensagens=total_msgs,
        hops_médios=2.5,
        ponto_único_falha=False,  # Sub-supervisores isolam falhas
        latência_simulada_ms=total_msgs * 50,
        complexidade_conexões=total_conexões,
        sobrevive_falha_hub=True,  # Coord. Técnico continua se Comercial cai
    )


# ============================================================
# 3. VISUALIZAÇÃO
# ============================================================

def exibir_topologia(resultado: SimulaçãoResult):
    """Exibe detalhes de uma topologia."""
    # Mapa de conexões
    console.print(Panel(
        "\n".join(
            f"  {a.nome} ↔ [{', '.join(a.conexões)}]"
            for a in resultado.agentes
        ),
        title=f"🔗 {resultado.topologia.value} — Conexões",
        border_style="cyan",
    ))

    # Métricas por agente
    table = Table(title=f"📊 {resultado.topologia.value} — Tráfego", show_lines=True)
    table.add_column("Agente", style="bold", width=20)
    table.add_column("Conexões", justify="center", width=10)
    table.add_column("Enviadas", justify="center", width=10)
    table.add_column("Recebidas", justify="center", width=10)
    table.add_column("Gargalo?", justify="center", width=10)

    for a in resultado.agentes:
        total = a.mensagens_enviadas + a.mensagens_recebidas
        é_gargalo = total > 3
        table.add_row(
            a.nome,
            str(len(a.conexões)),
            str(a.mensagens_enviadas),
            str(a.mensagens_recebidas),
            "[red]⚠️ Sim[/red]" if é_gargalo else "[green]Não[/green]",
        )

    console.print(table)


def exibir_comparação(resultados: list[SimulaçãoResult]):
    """Compara as 3 topologias lado a lado."""
    console.print("\n[bold cyan]═══ Comparação das Topologias ═══[/bold cyan]\n")

    table = Table(title="📊 Comparação", show_lines=True)
    table.add_column("Métrica", style="bold", width=25)

    for r in resultados:
        table.add_column(r.topologia.value, justify="center", width=18)

    métricas = [
        ("Agentes", lambda r: str(len(r.agentes))),
        ("Conexões únicas", lambda r: str(r.complexidade_conexões)),
        ("Mensagens no fluxo", lambda r: str(r.total_mensagens)),
        ("Hops médios", lambda r: f"{r.hops_médios:.1f}"),
        (
            "Latência simulada",
            lambda r: f"{r.latência_simulada_ms}ms",
        ),
        (
            "Ponto único de falha",
            lambda r: "[red]Sim[/red]" if r.ponto_único_falha else "[green]Não[/green]",
        ),
        (
            "Sobrevive falha de nó",
            lambda r: "[green]Sim[/green]" if r.sobrevive_falha_hub else "[red]Não[/red]",
        ),
    ]

    for nome, fn in métricas:
        table.add_row(nome, *[fn(r) for r in resultados])

    console.print(table)

    # Recomendações
    console.print(Panel(
        "[bold]Quando usar cada topologia:[/bold]\n\n"
        "[cyan]Hub-and-Spoke:[/cyan] Times pequenos (3-5 agentes), "
        "precisa de controle centralizado, aceita ponto único de falha.\n"
        "Exemplo: MVP, PoC, sistemas internos.\n\n"
        "[cyan]Mesh:[/cyan] Alta resiliência necessária, agentes precisam "
        "se comunicar livremente, time pequeno (mesh não escala).\n"
        "Exemplo: Brainstorming multi-agente, análise exploratória.\n\n"
        "[cyan]Hierárquica:[/cyan] Times grandes (6+ agentes), domínios "
        "separados, precisa escalar sem perder controle.\n"
        "Exemplo: Empresa com múltiplos departamentos, sistemas enterprise.",
        border_style="green",
        title="[bold green]💡 Guia de Decisão[/bold green]",
    ))


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    console.print(Panel(
        "[bold]aula5 — Simulador de Topologias de Comunicação[/bold]\n"
        "Cenário: Sistema de Atendimento Inteligente (SAI)\n"
        "Arquivo: 04_topology_simulator.py",
        border_style="cyan",
    ))

    hub = simular_hub_and_spoke()
    mesh = simular_mesh()
    hier = simular_hierárquica()

    for r in [hub, mesh, hier]:
        console.print(f"\n[bold]═══ {r.topologia.value} ═══[/bold]")
        exibir_topologia(r)

    exibir_comparação([hub, mesh, hier])

    console.print(
        "\n[dim]Para o SAI com 5 agentes: Hub-and-Spoke é o mais prático. "
        "Se crescer para 10+ agentes, migre para Hierárquica.[/dim]"
    )
