"""
aula4 — Comunicação entre Agentes: Handoffs, Contratos e Contexto
Arquivo 03: Calculadora de Budget de Contexto

Cenário: Sistema de Atendimento Inteligente (SAI)
Demonstra o problema do contexto infinito em cadeias de handoffs
e estratégias de compactação para manter o budget sob controle.

Execução: python aula4_comunicacao/03_context_budget.py
"""

from pydantic import BaseModel, Field
from rich.bar import Bar
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


# ============================================================
# 1. MODELO — Context Budget
# ============================================================

class ContextoHandoff(BaseModel):
    """Contexto passado em um handoff com métricas de tamanho."""
    agente_origem: str
    agente_destino: str
    campos: dict[str, int] = Field(
        description="Mapa campo → tamanho estimado em tokens"
    )

    @property
    def total_tokens(self) -> int:
        return sum(self.campos.values())


class BudgetAnalyzer(BaseModel):
    """Analisa budget de contexto de um pipeline multi-agente."""
    nome_pipeline: str
    budget_por_agente: int = Field(
        default=4000,
        description="Tokens máximos que cada agente recebe como contexto."
    )
    handoffs: list[ContextoHandoff] = Field(default_factory=list)

    def analisar(self) -> dict:
        """Analisa o pipeline e retorna métricas."""
        total_acumulado = 0
        por_handoff = []

        for h in self.handoffs:
            total_acumulado += h.total_tokens
            utilização = h.total_tokens / self.budget_por_agente
            status = "✅" if utilização <= 0.7 else "⚠️" if utilização <= 1.0 else "🔴"

            por_handoff.append({
                "handoff": f"{h.agente_origem} → {h.agente_destino}",
                "tokens": h.total_tokens,
                "utilização": utilização,
                "status": status,
                "campos": h.campos,
            })

        return {
            "total_acumulado": total_acumulado,
            "total_sem_compactação": total_acumulado,
            "handoffs": por_handoff,
            "budget_por_agente": self.budget_por_agente,
        }


# ============================================================
# 2. CENÁRIO — SAI sem compactação vs com compactação
# ============================================================

def pipeline_sem_compactação() -> BudgetAnalyzer:
    """Pipeline SAI passando TUDO em cada handoff (anti-padrão)."""
    return BudgetAnalyzer(
        nome_pipeline="SAI — Sem Compactação (anti-padrão)",
        budget_por_agente=4000,
        handoffs=[
            ContextoHandoff(
                agente_origem="Gateway",
                agente_destino="Triador",
                campos={
                    "texto_cliente": 800,
                    "histórico_10_tickets": 3500,
                    "dados_crm_completo": 1200,
                    "metadata_sessão": 200,
                },
            ),
            ContextoHandoff(
                agente_origem="Triador",
                agente_destino="Especialista",
                campos={
                    "texto_cliente": 800,        # Repassado inteiro
                    "histórico_10_tickets": 3500, # Repassado inteiro!
                    "dados_crm_completo": 1200,   # Repassado inteiro!
                    "classificação_triador": 150,
                    "output_triador": 400,
                },
            ),
            ContextoHandoff(
                agente_origem="Especialista",
                agente_destino="Redator",
                campos={
                    "texto_cliente": 800,        # Ainda aqui!
                    "histórico_10_tickets": 3500, # Ainda aqui!
                    "dados_crm_completo": 1200,
                    "classificação_triador": 150,
                    "output_triador": 400,
                    "diagnóstico_especialista": 600,
                    "logs_consultados": 900,
                },
            ),
        ],
    )


def pipeline_com_compactação() -> BudgetAnalyzer:
    """Pipeline SAI com princípio do mínimo contexto necessário."""
    return BudgetAnalyzer(
        nome_pipeline="SAI — Com Compactação (recomendado)",
        budget_por_agente=4000,
        handoffs=[
            ContextoHandoff(
                agente_origem="Gateway",
                agente_destino="Triador",
                campos={
                    "texto_cliente": 800,
                    "resumo_últimos_3_tickets": 300,  # Resumo, não histórico completo
                    "plano_cliente": 50,               # Só o plano, não CRM inteiro
                    "metadata_sessão": 100,
                },
            ),
            ContextoHandoff(
                agente_origem="Triador",
                agente_destino="Especialista",
                campos={
                    "resumo_problema": 150,    # Resumo, não texto original
                    "categoria_urgência": 50,  # Struct compacto
                    "contexto_cliente": 100,   # Plano + nº tickets anteriores
                },
            ),
            ContextoHandoff(
                agente_origem="Especialista",
                agente_destino="Redator",
                campos={
                    "diagnóstico": 300,       # Diagnóstico completo
                    "solução_passos": 200,    # Passos da solução
                    "tom_sugerido": 20,       # "empático"
                    "nome_cliente": 10,       # Só o nome
                },
            ),
        ],
    )


# ============================================================
# 3. VISUALIZAÇÃO
# ============================================================

def exibir_análise(analyzer: BudgetAnalyzer):
    """Exibe análise de budget com barras visuais."""

    resultado = analyzer.analisar()

    console.print(Panel(
        f"[bold]{analyzer.nome_pipeline}[/bold]\n"
        f"Budget por agente: {analyzer.budget_por_agente:,} tokens",
        border_style="cyan",
    ))

    table = Table(show_lines=True)
    table.add_column("Handoff", style="bold", width=25)
    table.add_column("Tokens", justify="right", width=10)
    table.add_column("Uso", justify="center", width=8)
    table.add_column("Budget", width=30)
    table.add_column("Status", justify="center", width=6)

    for h in resultado["handoffs"]:
        pct = h["utilização"]
        cor = "green" if pct <= 0.7 else "yellow" if pct <= 1.0 else "red"

        # Barra visual simples
        bar_width = 20
        filled = int(min(pct, 1.5) / 1.5 * bar_width)
        bar = f"[{cor}]{'█' * filled}[/{cor}]{'░' * (bar_width - filled)}"

        table.add_row(
            h["handoff"],
            f"{h['tokens']:,}",
            f"[{cor}]{pct:.0%}[/{cor}]",
            bar,
            h["status"],
        )

    console.print(table)

    # Detalhamento por campo
    for h_data, h_model in zip(resultado["handoffs"], analyzer.handoffs):
        detail_table = Table(
            title=f"📦 {h_data['handoff']}",
            show_lines=True,
            title_style="dim",
        )
        detail_table.add_column("Campo", width=30)
        detail_table.add_column("Tokens", justify="right", width=10)
        detail_table.add_column("% do Budget", justify="right", width=12)

        for campo, tokens in h_model.campos.items():
            pct = tokens / analyzer.budget_por_agente
            cor = "green" if pct <= 0.15 else "yellow" if pct <= 0.3 else "red"
            detail_table.add_row(
                campo,
                f"{tokens:,}",
                f"[{cor}]{pct:.0%}[/{cor}]",
            )

        console.print(detail_table)

    console.print(
        f"\n[bold]Total acumulado no pipeline:[/bold] "
        f"{resultado['total_acumulado']:,} tokens\n"
    )


def exibir_comparação(sem: BudgetAnalyzer, com: BudgetAnalyzer):
    """Compara os dois pipelines lado a lado."""

    r_sem = sem.analisar()
    r_com = com.analisar()

    console.print("\n[bold cyan]═══ Comparação: Sem vs Com Compactação ═══[/bold cyan]\n")

    table = Table(title="📊 Impacto da Compactação", show_lines=True)
    table.add_column("Métrica", style="bold", width=30)
    table.add_column("Sem Compactação", justify="right", width=18, style="red")
    table.add_column("Com Compactação", justify="right", width=18, style="green")
    table.add_column("Redução", justify="right", width=12)

    # Total de tokens
    total_sem = r_sem["total_acumulado"]
    total_com = r_com["total_acumulado"]
    redução = (total_sem - total_com) / total_sem

    table.add_row(
        "Tokens totais no pipeline",
        f"{total_sem:,}",
        f"{total_com:,}",
        f"[green]-{redução:.0%}[/green]",
    )

    # Handoff mais pesado
    max_sem = max(h["tokens"] for h in r_sem["handoffs"])
    max_com = max(h["tokens"] for h in r_com["handoffs"])
    table.add_row(
        "Maior handoff (tokens)",
        f"{max_sem:,}",
        f"{max_com:,}",
        f"[green]-{(max_sem - max_com) / max_sem:.0%}[/green]",
    )

    # Handoffs acima do budget
    over_sem = sum(1 for h in r_sem["handoffs"] if h["utilização"] > 1.0)
    over_com = sum(1 for h in r_com["handoffs"] if h["utilização"] > 1.0)
    table.add_row(
        "Handoffs acima do budget",
        f"[red]{over_sem}[/red]",
        f"[green]{over_com}[/green]",
        "—",
    )

    console.print(table)

    console.print(Panel(
        "[bold]Princípio do Mínimo Contexto Necessário:[/bold]\n\n"
        "Cada handoff deve transferir APENAS o que o próximo agente precisa.\n"
        "Não repasse histórico completo, CRM inteiro ou logs brutos.\n"
        "Resuma, filtre e compacte antes de passar adiante.\n\n"
        f"Neste exemplo: [green]-{redução:.0%} de tokens[/green] "
        f"com a mesma qualidade de atendimento.",
        border_style="green",
        title="[bold green]💡 Lição[/bold green]",
    ))


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    console.print(Panel(
        "[bold]aula4 — Calculadora de Budget de Contexto[/bold]\n"
        "Cenário: Sistema de Atendimento Inteligente (SAI)\n"
        "Arquivo: 03_context_budget.py",
        border_style="cyan",
    ))

    sem = pipeline_sem_compactação()
    com = pipeline_com_compactação()

    console.print("\n[bold red]═══ Pipeline SEM Compactação ═══[/bold red]\n")
    exibir_análise(sem)

    console.print("\n[bold green]═══ Pipeline COM Compactação ═══[/bold green]\n")
    exibir_análise(com)

    exibir_comparação(sem, com)
