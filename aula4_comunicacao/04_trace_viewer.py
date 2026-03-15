"""
aula4 — Comunicação entre Agentes: Handoffs, Contratos e Contexto
Arquivo 04: Visualizador de Trace End-to-End

Cenário: Sistema de Atendimento Inteligente (SAI)
Demonstra como rastrear uma requisição do início ao fim,
com correlation_id, timeline visual e diagnóstico de gargalos.

Execução: python aula4_comunicacao/04_trace_viewer.py
"""

import random
import uuid
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


# ============================================================
# 1. MODELOS — Trace e Spans
# ============================================================

class SpanStatus(str, Enum):
    OK = "ok"
    ERRO = "erro"
    TIMEOUT = "timeout"
    RETRY = "retry"


class Span(BaseModel):
    """Um span é uma operação individual dentro do trace."""
    span_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:6])
    agente: str
    operação: str
    início: datetime
    duração_ms: int = Field(ge=0)
    status: SpanStatus = SpanStatus.OK
    tokens_input: int = Field(default=0, ge=0)
    tokens_output: int = Field(default=0, ge=0)
    metadata: dict = Field(default_factory=dict)
    parent_span_id: Optional[str] = None

    @property
    def fim(self) -> datetime:
        return self.início + timedelta(milliseconds=self.duração_ms)


class Trace(BaseModel):
    """Trace completo de uma requisição end-to-end."""
    correlation_id: str
    ticket_id: str
    início: datetime
    spans: list[Span] = Field(default_factory=list)

    @property
    def duração_total_ms(self) -> int:
        if not self.spans:
            return 0
        primeiro = min(s.início for s in self.spans)
        último = max(s.fim for s in self.spans)
        return int((último - primeiro).total_seconds() * 1000)

    @property
    def tokens_total(self) -> int:
        return sum(s.tokens_input + s.tokens_output for s in self.spans)

    @property
    def custo_estimado(self) -> float:
        """Custo estimado em USD (modelo médio ~$3/1M tokens input, $15/1M output)."""
        input_cost = sum(s.tokens_input for s in self.spans) * 3.0 / 1_000_000
        output_cost = sum(s.tokens_output for s in self.spans) * 15.0 / 1_000_000
        return input_cost + output_cost

    def diagnosticar_gargalos(self, threshold_ms: int = 3000) -> list[str]:
        """Identifica gargalos no trace."""
        avisos = []
        for s in self.spans:
            if s.duração_ms > threshold_ms:
                avisos.append(
                    f"⚠️  {s.agente}/{s.operação}: {s.duração_ms:,}ms "
                    f"(acima do threshold de {threshold_ms:,}ms)"
                )
            if s.status == SpanStatus.RETRY:
                avisos.append(
                    f"🔄 {s.agente}/{s.operação}: retry executado "
                    f"(tentativa {s.metadata.get('tentativa', '?')})"
                )
            if s.status == SpanStatus.ERRO:
                avisos.append(
                    f"🔴 {s.agente}/{s.operação}: ERRO — {s.metadata.get('erro', 'desconhecido')}"
                )
        return avisos


# ============================================================
# 2. SIMULAÇÃO — Trace de um atendimento completo
# ============================================================

def simular_trace_normal() -> Trace:
    """Simula trace de um atendimento normal (sem erros)."""
    agora = datetime.now()
    correlation_id = f"SAI-{str(uuid.uuid4())[:8]}"

    return Trace(
        correlation_id=correlation_id,
        ticket_id="SAI-2026-0042",
        início=agora,
        spans=[
            Span(
                agente="Gateway", operação="receber_ticket",
                início=agora,
                duração_ms=45,
                tokens_input=0, tokens_output=0,
                metadata={"canal": "chat"},
            ),
            Span(
                agente="Triador", operação="classificar",
                início=agora + timedelta(milliseconds=50),
                duração_ms=1200,
                tokens_input=850, tokens_output=150,
                metadata={"categoria": "técnico", "urgência": 3, "confidence": 0.92},
            ),
            Span(
                agente="Triador", operação="buscar_histórico",
                início=agora + timedelta(milliseconds=50),
                duração_ms=380,
                tokens_input=0, tokens_output=0,
                metadata={"tickets_encontrados": 2},
            ),
            Span(
                agente="Especialista Técnico", operação="consultar_docs",
                início=agora + timedelta(milliseconds=1300),
                duração_ms=890,
                tokens_input=300, tokens_output=0,
                metadata={"docs_relevantes": 3},
            ),
            Span(
                agente="Especialista Técnico", operação="diagnosticar",
                início=agora + timedelta(milliseconds=2200),
                duração_ms=2800,
                tokens_input=1200, tokens_output=600,
                metadata={"confidence": 0.88},
            ),
            Span(
                agente="Redator", operação="gerar_resposta",
                início=agora + timedelta(milliseconds=5100),
                duração_ms=1900,
                tokens_input=800, tokens_output=450,
                metadata={"tom": "empático", "template": "suporte_técnico"},
            ),
            Span(
                agente="Gateway", operação="enviar_resposta",
                início=agora + timedelta(milliseconds=7050),
                duração_ms=120,
                tokens_input=0, tokens_output=0,
                metadata={"canal": "chat"},
            ),
        ],
    )


def simular_trace_com_retry() -> Trace:
    """Simula trace com falha e retry."""
    agora = datetime.now()
    correlation_id = f"SAI-{str(uuid.uuid4())[:8]}"

    return Trace(
        correlation_id=correlation_id,
        ticket_id="SAI-2026-0099",
        início=agora,
        spans=[
            Span(
                agente="Gateway", operação="receber_ticket",
                início=agora,
                duração_ms=50,
            ),
            Span(
                agente="Triador", operação="classificar",
                início=agora + timedelta(milliseconds=55),
                duração_ms=1100,
                tokens_input=900, tokens_output=150,
                metadata={"confidence": 0.85},
            ),
            # Primeira tentativa do Especialista — FALHA
            Span(
                agente="Especialista Técnico", operação="diagnosticar",
                início=agora + timedelta(milliseconds=1200),
                duração_ms=5200,  # Timeout!
                status=SpanStatus.TIMEOUT,
                tokens_input=1200, tokens_output=0,
                metadata={"erro": "timeout após 5s", "tentativa": 1},
            ),
            # Retry — sucesso
            Span(
                agente="Especialista Técnico", operação="diagnosticar",
                início=agora + timedelta(milliseconds=8500),  # Após backoff de 2s
                duração_ms=2600,
                status=SpanStatus.RETRY,
                tokens_input=1200, tokens_output=600,
                metadata={"confidence": 0.82, "tentativa": 2},
            ),
            Span(
                agente="Redator", operação="gerar_resposta",
                início=agora + timedelta(milliseconds=11200),
                duração_ms=1800,
                tokens_input=800, tokens_output=400,
            ),
            Span(
                agente="Gateway", operação="enviar_resposta",
                início=agora + timedelta(milliseconds=13100),
                duração_ms=100,
            ),
        ],
    )


# ============================================================
# 3. VISUALIZAÇÃO
# ============================================================

def exibir_timeline(trace: Trace):
    """Exibe timeline visual do trace."""
    console.print(f"\n[bold]🔗 Correlation ID:[/bold] [yellow]{trace.correlation_id}[/yellow]")
    console.print(f"[bold]🎫 Ticket:[/bold] {trace.ticket_id}")
    console.print(f"[bold]⏱️  Duração total:[/bold] {trace.duração_total_ms:,}ms")
    console.print(f"[bold]🪙 Tokens:[/bold] {trace.tokens_total:,}")
    console.print(f"[bold]💰 Custo estimado:[/bold] ${trace.custo_estimado:.4f}\n")

    # Timeline
    if not trace.spans:
        return

    total_ms = trace.duração_total_ms or 1
    bar_width = 50

    table = Table(show_lines=False, show_header=True, padding=(0, 1))
    table.add_column("Agente", style="bold", width=22)
    table.add_column("Operação", width=18)
    table.add_column("Timeline", width=bar_width + 2)
    table.add_column("Dur.", justify="right", width=8)
    table.add_column("Tokens", justify="right", width=8)
    table.add_column("Status", justify="center", width=8)

    primeiro_inicio = min(s.início for s in trace.spans)

    cor_status = {
        SpanStatus.OK: "green",
        SpanStatus.ERRO: "red",
        SpanStatus.TIMEOUT: "red",
        SpanStatus.RETRY: "yellow",
    }
    ícone_status = {
        SpanStatus.OK: "✅",
        SpanStatus.ERRO: "❌",
        SpanStatus.TIMEOUT: "⏰",
        SpanStatus.RETRY: "🔄",
    }

    for span in trace.spans:
        offset_ms = int((span.início - primeiro_inicio).total_seconds() * 1000)
        start_pos = int(offset_ms / total_ms * bar_width)
        span_width = max(1, int(span.duração_ms / total_ms * bar_width))

        cor = cor_status[span.status]
        bar = " " * start_pos + f"[{cor}]{'█' * span_width}[/{cor}]"

        tokens = span.tokens_input + span.tokens_output
        table.add_row(
            span.agente,
            span.operação,
            bar,
            f"{span.duração_ms:,}ms",
            f"{tokens:,}" if tokens else "—",
            f"{ícone_status[span.status]}",
        )

    console.print(table)


def exibir_diagnóstico(trace: Trace):
    """Exibe diagnóstico de gargalos."""
    avisos = trace.diagnosticar_gargalos(threshold_ms=3000)

    if avisos:
        console.print(Panel(
            "\n".join(avisos),
            title="[bold yellow]🔍 Diagnóstico de Gargalos[/bold yellow]",
            border_style="yellow",
            padding=(0, 2),
        ))
    else:
        console.print(Panel(
            "[green]✓ Nenhum gargalo detectado. Pipeline saudável.[/green]",
            title="[bold green]✓ Pipeline OK[/bold green]",
            border_style="green",
        ))


def exibir_métricas_por_agente(trace: Trace):
    """Métricas agrupadas por agente."""
    agentes: dict = {}
    for s in trace.spans:
        if s.agente not in agentes:
            agentes[s.agente] = {"duração": 0, "tokens": 0, "spans": 0, "erros": 0}
        agentes[s.agente]["duração"] += s.duração_ms
        agentes[s.agente]["tokens"] += s.tokens_input + s.tokens_output
        agentes[s.agente]["spans"] += 1
        if s.status in (SpanStatus.ERRO, SpanStatus.TIMEOUT):
            agentes[s.agente]["erros"] += 1

    table = Table(title="📊 Métricas por Agente", show_lines=True)
    table.add_column("Agente", style="bold", width=22)
    table.add_column("Duração", justify="right", width=10)
    table.add_column("Tokens", justify="right", width=10)
    table.add_column("Operações", justify="center", width=10)
    table.add_column("Erros", justify="center", width=8)

    for agente, m in agentes.items():
        pct_tempo = m["duração"] / trace.duração_total_ms * 100
        cor_erro = "red" if m["erros"] > 0 else "green"
        table.add_row(
            agente,
            f"{m['duração']:,}ms ({pct_tempo:.0f}%)",
            f"{m['tokens']:,}",
            str(m["spans"]),
            Text(str(m["erros"]), style=cor_erro),
        )

    console.print(table)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    console.print(Panel(
        "[bold]aula4 — Visualizador de Trace End-to-End[/bold]\n"
        "Cenário: Sistema de Atendimento Inteligente (SAI)\n"
        "Arquivo: 04_trace_viewer.py",
        border_style="cyan",
    ))

    # Trace 1: Normal
    console.print("\n[bold green]═══ Trace 1: Atendimento Normal ═══[/bold green]")
    trace_normal = simular_trace_normal()
    exibir_timeline(trace_normal)
    exibir_métricas_por_agente(trace_normal)
    exibir_diagnóstico(trace_normal)

    # Trace 2: Com retry
    console.print("\n[bold yellow]═══ Trace 2: Atendimento com Retry ═══[/bold yellow]")
    trace_retry = simular_trace_com_retry()
    exibir_timeline(trace_retry)
    exibir_métricas_por_agente(trace_retry)
    exibir_diagnóstico(trace_retry)

    # Comparação
    console.print("\n[bold cyan]═══ Comparação ═══[/bold cyan]\n")
    table = Table(show_lines=True)
    table.add_column("Métrica", style="bold", width=25)
    table.add_column("Normal", justify="right", width=15, style="green")
    table.add_column("Com Retry", justify="right", width=15, style="yellow")

    table.add_row("Duração total", f"{trace_normal.duração_total_ms:,}ms", f"{trace_retry.duração_total_ms:,}ms")
    table.add_row("Tokens totais", f"{trace_normal.tokens_total:,}", f"{trace_retry.tokens_total:,}")
    table.add_row("Custo", f"${trace_normal.custo_estimado:.4f}", f"${trace_retry.custo_estimado:.4f}")
    table.add_row(
        "Spans com erro",
        "0",
        str(sum(1 for s in trace_retry.spans if s.status in (SpanStatus.ERRO, SpanStatus.TIMEOUT))),
    )

    console.print(table)
    console.print(
        "\n[dim]Rastreabilidade não é opcional. É o que permite debugar "
        "um sistema multi-agente em produção.[/dim]"
    )
