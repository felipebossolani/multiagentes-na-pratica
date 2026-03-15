"""
aula5 — Estado em Sistemas Multi-Agente e Topologias
Arquivo 02: Checkpoint Manager — Save, Load e Recovery

Cenário: Sistema de Atendimento Inteligente (SAI)
Demonstra checkpointing em pontos estratégicos, persistência
em JSON e recuperação automática após falha simulada.

Execução: python aula5_estado/02_checkpoint_manager.py
"""

import json
import os
import tempfile
import time
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


# ============================================================
# 1. MODELOS
# ============================================================

class EtapaStatus(str, Enum):
    PENDENTE = "pendente"
    EXECUTANDO = "executando"
    CONCLUÍDA = "concluída"
    FALHOU = "falhou"
    RECUPERADA = "recuperada"


class EtapaCheckpoint(BaseModel):
    """Estado de uma etapa do pipeline."""
    nome: str
    status: EtapaStatus = EtapaStatus.PENDENTE
    resultado: Optional[dict[str, Any]] = None
    tentativas: int = 0
    duração_ms: int = 0
    timestamp: Optional[datetime] = None


class PipelineState(BaseModel):
    """Estado completo do pipeline, persistível como checkpoint."""
    ticket_id: str
    etapas: list[EtapaCheckpoint]
    etapa_atual: int = 0
    início: datetime = Field(default_factory=datetime.now)
    checkpoints_salvos: int = 0
    recuperado_de_falha: bool = False

    @property
    def progresso(self) -> float:
        concluídas = sum(1 for e in self.etapas if e.status == EtapaStatus.CONCLUÍDA)
        return concluídas / len(self.etapas) if self.etapas else 0.0

    @property
    def próxima_etapa(self) -> Optional[EtapaCheckpoint]:
        for e in self.etapas:
            if e.status in (EtapaStatus.PENDENTE, EtapaStatus.FALHOU):
                return e
        return None


# ============================================================
# 2. CHECKPOINT MANAGER
# ============================================================

class CheckpointManager:
    """Gerencia salvamento e recuperação de checkpoints."""

    def __init__(self, diretório: str):
        self.diretório = diretório
        os.makedirs(diretório, exist_ok=True)

    def _caminho(self, ticket_id: str) -> str:
        return os.path.join(self.diretório, f"{ticket_id}.json")

    def salvar(self, state: PipelineState) -> str:
        """Salva checkpoint em disco."""
        caminho = self._caminho(state.ticket_id)
        state.checkpoints_salvos += 1
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(state.model_dump_json(indent=2))
        return caminho

    def carregar(self, ticket_id: str) -> Optional[PipelineState]:
        """Carrega checkpoint do disco, se existir."""
        caminho = self._caminho(ticket_id)
        if not os.path.exists(caminho):
            return None
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
        return PipelineState(**dados)

    def existe(self, ticket_id: str) -> bool:
        return os.path.exists(self._caminho(ticket_id))

    def limpar(self, ticket_id: str) -> None:
        caminho = self._caminho(ticket_id)
        if os.path.exists(caminho):
            os.remove(caminho)


# ============================================================
# 3. SIMULAÇÃO DO PIPELINE
# ============================================================

def criar_pipeline() -> PipelineState:
    """Cria o pipeline do SAI com 4 etapas."""
    return PipelineState(
        ticket_id="SAI-2026-0042",
        etapas=[
            EtapaCheckpoint(nome="triagem"),
            EtapaCheckpoint(nome="diagnóstico"),
            EtapaCheckpoint(nome="redação"),
            EtapaCheckpoint(nome="envio"),
        ],
    )


def executar_etapa(etapa: EtapaCheckpoint, simular_falha: bool = False) -> None:
    """Simula execução de uma etapa."""
    etapa.status = EtapaStatus.EXECUTANDO
    etapa.tentativas += 1
    etapa.timestamp = datetime.now()

    # Simular processamento
    time.sleep(0.1)

    if simular_falha:
        etapa.status = EtapaStatus.FALHOU
        etapa.duração_ms = 5200
        raise RuntimeError(f"Falha simulada na etapa '{etapa.nome}': timeout da API")

    # Sucesso
    etapa.status = EtapaStatus.CONCLUÍDA
    etapa.duração_ms = {
        "triagem": 1200, "diagnóstico": 2800,
        "redação": 1900, "envio": 120,
    }.get(etapa.nome, 1000)
    etapa.resultado = {"ok": True, "etapa": etapa.nome}


def executar_pipeline(
    state: PipelineState,
    manager: CheckpointManager,
    falhar_na_etapa: Optional[str] = None,
) -> PipelineState:
    """Executa o pipeline com checkpointing entre etapas."""

    console.print(f"\n[bold]Executando pipeline para ticket {state.ticket_id}...[/bold]")
    if state.recuperado_de_falha:
        console.print("[yellow]♻️  Recuperado de checkpoint — retomando de onde parou.[/yellow]")

    for i, etapa in enumerate(state.etapas):
        if etapa.status == EtapaStatus.CONCLUÍDA:
            console.print(f"  [dim]⏭️  {etapa.nome}: já concluída (checkpoint)[/dim]")
            continue

        state.etapa_atual = i
        simular_falha = (etapa.nome == falhar_na_etapa and etapa.tentativas == 0)

        try:
            console.print(f"  [cyan]▶ Executando: {etapa.nome}...[/cyan]", end=" ")
            executar_etapa(etapa, simular_falha=simular_falha)
            console.print(f"[green]✅ OK ({etapa.duração_ms}ms)[/green]")

            # Checkpoint após cada etapa concluída
            caminho = manager.salvar(state)
            console.print(f"    [dim]💾 Checkpoint #{state.checkpoints_salvos} salvo[/dim]")

        except RuntimeError as e:
            console.print(f"[red]❌ FALHA[/red]")
            console.print(f"    [red]{e}[/red]")
            manager.salvar(state)  # Salva mesmo na falha
            console.print(f"    [dim]💾 Checkpoint de falha salvo[/dim]")
            return state

    state.etapa_atual = len(state.etapas)
    manager.limpar(state.ticket_id)  # Limpa checkpoint após sucesso total
    console.print(f"\n[green]✅ Pipeline completo! Checkpoint limpo.[/green]")
    return state


# ============================================================
# 4. VISUALIZAÇÃO
# ============================================================

def exibir_estado_pipeline(state: PipelineState, título: str = "Estado do Pipeline"):
    cor_status = {
        EtapaStatus.PENDENTE: "dim",
        EtapaStatus.EXECUTANDO: "cyan",
        EtapaStatus.CONCLUÍDA: "green",
        EtapaStatus.FALHOU: "red",
        EtapaStatus.RECUPERADA: "yellow",
    }
    ícone = {
        EtapaStatus.PENDENTE: "⬜",
        EtapaStatus.EXECUTANDO: "▶️",
        EtapaStatus.CONCLUÍDA: "✅",
        EtapaStatus.FALHOU: "❌",
        EtapaStatus.RECUPERADA: "♻️",
    }

    table = Table(title=título, show_lines=True)
    table.add_column("Etapa", style="bold", width=18)
    table.add_column("Status", justify="center", width=14)
    table.add_column("Tentativas", justify="center", width=12)
    table.add_column("Duração", justify="right", width=10)

    for etapa in state.etapas:
        cor = cor_status[etapa.status]
        table.add_row(
            f"{ícone[etapa.status]} {etapa.nome}",
            f"[{cor}]{etapa.status.value}[/{cor}]",
            str(etapa.tentativas),
            f"{etapa.duração_ms:,}ms" if etapa.duração_ms else "—",
        )

    console.print(table)
    console.print(
        f"  Progresso: {state.progresso:.0%} | "
        f"Checkpoints: {state.checkpoints_salvos} | "
        f"Recuperado: {'sim' if state.recuperado_de_falha else 'não'}\n"
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    console.print(Panel(
        "[bold]aula5 — Checkpoint Manager[/bold]\n"
        "Cenário: Sistema de Atendimento Inteligente (SAI)\n"
        "Arquivo: 02_checkpoint_manager.py",
        border_style="cyan",
    ))

    # Usar diretório temporário
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = CheckpointManager(tmpdir)

        # === Execução 1: Falha na etapa "diagnóstico" ===
        console.print("\n[bold red]═══ Execução 1: Pipeline com falha ═══[/bold red]")
        state = criar_pipeline()
        state = executar_pipeline(state, manager, falhar_na_etapa="diagnóstico")
        exibir_estado_pipeline(state, "📊 Após Falha")

        # === Execução 2: Recovery do checkpoint ===
        console.print("\n[bold green]═══ Execução 2: Recovery do checkpoint ═══[/bold green]")
        state_recuperado = manager.carregar("SAI-2026-0042")

        if state_recuperado:
            console.print("[yellow]📂 Checkpoint encontrado! Retomando...[/yellow]")
            state_recuperado.recuperado_de_falha = True
            # Resetar etapa que falhou para tentar novamente
            for e in state_recuperado.etapas:
                if e.status == EtapaStatus.FALHOU:
                    e.status = EtapaStatus.PENDENTE
            state_recuperado = executar_pipeline(
                state_recuperado, manager, falhar_na_etapa=None
            )
            exibir_estado_pipeline(state_recuperado, "📊 Após Recovery")
        else:
            console.print("[red]Nenhum checkpoint encontrado.[/red]")

        # === Comparação ===
        console.print("\n[bold cyan]═══ Comparação ═══[/bold cyan]\n")
        table = Table(show_lines=True)
        table.add_column("Métrica", style="bold", width=30)
        table.add_column("Sem Checkpoint", justify="center", width=18)
        table.add_column("Com Checkpoint", justify="center", width=18)
        table.add_row("Etapas reexecutadas", "[red]4 (todas)[/red]", "[green]2 (só pendentes)[/green]")
        table.add_row("Trabalho perdido", "[red]Triagem (1.2s)[/red]", "[green]Nenhum[/green]")
        table.add_row("Recovery automático", "[red]Não[/red]", "[green]Sim[/green]")
        console.print(table)

    console.print(
        "\n[dim]Checkpoint a cada etapa concluída. "
        "Custo: milissegundos de I/O. Benefício: nunca perder trabalho.[/dim]"
    )
