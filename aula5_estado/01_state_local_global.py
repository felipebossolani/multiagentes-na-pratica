"""
aula5 — Estado em Sistemas Multi-Agente e Topologias
Arquivo 01: Estado Local vs Estado Global

Cenário: Sistema de Atendimento Inteligente (SAI)
Demonstra os trade-offs entre estado local (por agente) e
estado global (compartilhado), com simulação de inconsistências.

Execução: python aula5_estado/01_state_local_global.py
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


# ============================================================
# 1. MODELOS
# ============================================================

class EstadoLocal(BaseModel):
    """Estado privado de um agente. Outros agentes NÃO vêem."""
    agente: str
    dados: dict[str, Any] = Field(default_factory=dict)
    versão: int = 0

    def atualizar(self, chave: str, valor: Any) -> None:
        self.dados[chave] = valor
        self.versão += 1


class EstadoGlobal(BaseModel):
    """Estado compartilhado entre todos os agentes."""
    ticket_id: str
    status: str = "aberto"
    categoria: Optional[str] = None
    urgência: Optional[int] = None
    agente_atual: Optional[str] = None
    confidence_pipeline: float = 0.0
    erros: list[str] = Field(default_factory=list)
    histórico_ações: list[str] = Field(default_factory=list)
    versão: int = 0
    última_atualização: datetime = Field(default_factory=datetime.now)

    def atualizar(self, agente: str, **kwargs) -> None:
        for k, v in kwargs.items():
            if hasattr(self, k):
                setattr(self, k, v)
        self.agente_atual = agente
        self.histórico_ações.append(
            f"{agente}: {', '.join(f'{k}={v}' for k, v in kwargs.items())}"
        )
        self.versão += 1
        self.última_atualização = datetime.now()


# ============================================================
# 2. VISUALIZAÇÃO
# ============================================================

def exibir_estado_global(state: EstadoGlobal) -> None:
    table = Table(title="🌐 Estado Global", show_lines=True)
    table.add_column("Campo", style="bold", width=22)
    table.add_column("Valor", width=50)

    campos = [
        ("ticket_id", state.ticket_id),
        ("status", state.status),
        ("categoria", state.categoria or "—"),
        ("urgência", str(state.urgência) if state.urgência else "—"),
        ("agente_atual", state.agente_atual or "—"),
        ("confidence", f"{state.confidence_pipeline:.0%}"),
        ("erros", str(len(state.erros))),
        ("versão", str(state.versão)),
    ]
    for campo, valor in campos:
        table.add_row(campo, str(valor))

    console.print(table)

    if state.histórico_ações:
        console.print(Panel(
            "\n".join(f"  v{i+1}: {a}" for i, a in enumerate(state.histórico_ações)),
            title="📜 Histórico de Ações no Estado Global",
            border_style="dim",
        ))


def exibir_estados_locais(locais: list[EstadoLocal]) -> None:
    for local in locais:
        conteúdo = "\n".join(
            f"  {k}: {v}" for k, v in local.dados.items()
        )
        console.print(Panel(
            f"[dim]Versão: {local.versão}[/dim]\n{conteúdo}",
            title=f"🔒 Estado Local — {local.agente}",
            border_style="blue",
        ))


# ============================================================
# 3. SIMULAÇÃO — Padrão Recomendado
# ============================================================

def simular_padrão_recomendado():
    """Padrão: estado mínimo global + estado rico local."""
    console.print("\n[bold green]═══ Padrão Recomendado: Mínimo Global + Rico Local ═══[/bold green]\n")

    global_state = EstadoGlobal(ticket_id="SAI-2026-0042")
    local_triador = EstadoLocal(agente="Triador")
    local_especialista = EstadoLocal(agente="Especialista Técnico")
    local_redator = EstadoLocal(agente="Redator")

    # Step 1: Triador
    console.print("[bold]Step 1:[/bold] Triador classifica...\n")
    local_triador.atualizar("scores_categorias", {
        "técnico": 0.92, "comercial": 0.05, "financeiro": 0.03
    })
    local_triador.atualizar("tokens_usados", 850)
    local_triador.atualizar("modelo_usado", "gpt-4o-mini")
    local_triador.atualizar("latência_ms", 1200)

    global_state.atualizar(
        "Triador",
        categoria="técnico", urgência=3,
        confidence_pipeline=0.92, status="em_processamento",
    )

    # Step 2: Especialista
    console.print("[bold]Step 2:[/bold] Especialista diagnostica...\n")
    local_especialista.atualizar("docs_consultados", [
        "KB-1234: Cache de permissões",
        "KB-5678: Migração de planos",
    ])
    local_especialista.atualizar("logs_analisados", 47)
    local_especialista.atualizar("tokens_usados", 1800)

    global_state.atualizar(
        "Especialista Técnico",
        confidence_pipeline=0.81, status="diagnóstico_concluído",
    )

    # Step 3: Redator
    console.print("[bold]Step 3:[/bold] Redator gera resposta...\n")
    local_redator.atualizar("template_usado", "suporte_técnico_empático")
    local_redator.atualizar("rascunhos_gerados", 2)
    local_redator.atualizar("tokens_usados", 1250)

    global_state.atualizar(
        "Redator",
        confidence_pipeline=0.81, status="resposta_pronta",
    )

    # Exibir
    exibir_estado_global(global_state)
    exibir_estados_locais([local_triador, local_especialista, local_redator])

    total_tokens = sum(
        el.dados.get("tokens_usados", 0)
        for el in [local_triador, local_especialista, local_redator]
    )
    console.print(Panel(
        f"[bold]Estado Global:[/bold] versão {global_state.versão}, "
        f"{len(global_state.histórico_ações)} ações registradas\n"
        f"[bold]Estados Locais:[/bold] {total_tokens:,} tokens totais "
        f"(detalhes que NÃO poluem o global)\n\n"
        "[dim]O Global sabe O QUE aconteceu. O Local sabe COMO aconteceu.[/dim]",
        title="[bold green]💡 Resumo[/bold green]",
        border_style="green",
    ))


# ============================================================
# 4. ANTI-PADRÃO — Tudo no global
# ============================================================

def simular_anti_padrão_tudo_global():
    """Anti-padrão: jogar tudo no estado global."""
    console.print("\n[bold red]═══ Anti-Padrão: Tudo no Estado Global ═══[/bold red]\n")

    class EstadoGlobalInchado(BaseModel):
        ticket_id: str
        status: str = "aberto"
        categoria: Optional[str] = None
        urgência: Optional[int] = None
        # Dados que NÃO deveriam estar aqui:
        scores_categorias: Optional[dict] = None
        tokens_triador: int = 0
        modelo_triador: Optional[str] = None
        latência_triador_ms: int = 0
        docs_consultados: list[str] = Field(default_factory=list)
        logs_analisados: int = 0
        tokens_especialista: int = 0
        hipóteses_testadas: int = 0
        template_usado: Optional[str] = None
        rascunhos_gerados: int = 0
        tokens_redator: int = 0

    state = EstadoGlobalInchado(ticket_id="SAI-2026-0042")
    campos_total = len(type(state).model_fields)

    table = Table(title="🔴 Estado Global Inchado", show_lines=True)
    table.add_column("Campo", width=25)
    table.add_column("Deveria estar no Global?", justify="center", width=25)

    campos_análise = [
        ("ticket_id", True), ("status", True), ("categoria", True),
        ("urgência", True), ("scores_categorias", False),
        ("tokens_triador", False), ("modelo_triador", False),
        ("latência_triador_ms", False), ("docs_consultados", False),
        ("logs_analisados", False), ("tokens_especialista", False),
        ("hipóteses_testadas", False), ("template_usado", False),
        ("rascunhos_gerados", False), ("tokens_redator", False),
    ]

    erros = 0
    for campo, deveria in campos_análise:
        if deveria:
            table.add_row(campo, "[green]✅ Sim[/green]")
        else:
            table.add_row(campo, "[red]❌ Não — mover para Local[/red]")
            erros += 1

    console.print(table)
    console.print(
        f"\n[red]{erros}/{campos_total} campos ({erros/campos_total:.0%}) "
        f"estão no lugar errado.[/red]"
    )
    console.print(
        "[dim]Estado global inchado = mais tokens por mensagem = mais custo = mais lento.[/dim]\n"
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    console.print(Panel(
        "[bold]aula5 — Estado Local vs Estado Global[/bold]\n"
        "Cenário: Sistema de Atendimento Inteligente (SAI)\n"
        "Arquivo: 01_state_local_global.py",
        border_style="cyan",
    ))

    simular_padrão_recomendado()
    simular_anti_padrão_tudo_global()

    console.print(Panel(
        "[bold]Regra de ouro:[/bold]\n\n"
        "Global = o MÍNIMO para coordenação (status, categoria, confidence)\n"
        "Local  = o MÁXIMO para execução (docs, logs, tokens, métricas)\n\n"
        "Se outro agente não precisa desse dado para trabalhar, é Local.",
        border_style="cyan",
    ))
