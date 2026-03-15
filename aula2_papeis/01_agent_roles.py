"""
aula2 — Papéis de Agentes e Modelagem de Responsabilidades
Arquivo 01: Definição de papéis com Pydantic

Cenário: Sistema de Atendimento Inteligente (SAI)
Demonstra como modelar papéis de agentes de forma estruturada,
com validação automática e visualização rica.

Execução: python aula2_papeis/01_agent_roles.py
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


# ============================================================
# 1. ENUMS — Categorias padronizadas
# ============================================================

class Especialização(str, Enum):
    GENERALISTA = "generalista"
    ESPECIALISTA = "especialista"
    HÍBRIDO = "híbrido"


class NívelAutonomia(str, Enum):
    """Quanto o agente pode decidir sozinho."""
    TOTAL = "total"          # Decide e executa sem aprovação
    PARCIAL = "parcial"      # Decide, mas precisa de aprovação em casos críticos
    MÍNIMA = "mínima"        # Só executa o que foi delegado


class CategoriaFerramenta(str, Enum):
    BUSCA = "busca"
    BANCO_DADOS = "banco_dados"
    API_EXTERNA = "api_externa"
    GERAÇÃO_TEXTO = "geração_texto"
    CLASSIFICAÇÃO = "classificação"
    NOTIFICAÇÃO = "notificação"


# ============================================================
# 2. MODELOS — Estrutura de um papel de agente
# ============================================================

class Ferramenta(BaseModel):
    """Uma ferramenta disponível para o agente."""
    nome: str
    categoria: CategoriaFerramenta
    descrição: str = Field(max_length=200)


class PapelAgente(BaseModel):
    """
    Definição completa de um papel de agente.

    Regra de ouro: se a descrição do papel precisa de mais
    de uma frase, o papel está difuso demais.
    """
    nome: str = Field(min_length=2, max_length=50)
    descrição_curta: str = Field(
        max_length=100,
        description="UMA frase que define o papel. Se precisar de duas, está difuso."
    )
    responsabilidade: str = Field(
        description="O que este agente FAZ — verbos de ação."
    )
    inputs_esperados: list[str] = Field(
        min_length=1,
        description="O que o agente RECEBE para trabalhar."
    )
    outputs_esperados: list[str] = Field(
        min_length=1,
        description="O que o agente ENTREGA como resultado."
    )
    ferramentas: list[Ferramenta] = Field(
        default_factory=list,
        description="Ferramentas que o agente usa. Máximo 3 por agente."
    )
    especialização: Especialização = Especialização.ESPECIALISTA
    autonomia: NívelAutonomia = NívelAutonomia.PARCIAL
    pode_escalonar_para: Optional[str] = Field(
        default=None,
        description="Nome do agente para quem escalonar em caso de dúvida."
    )

    @field_validator("ferramentas")
    @classmethod
    def max_ferramentas(cls, v):
        if len(v) > 3:
            raise ValueError(
                f"Agente com {len(v)} ferramentas. Máximo recomendado: 3. "
                "Agentes com muitas ferramentas ficam confusos."
            )
        return v

    @field_validator("descrição_curta")
    @classmethod
    def uma_frase_apenas(cls, v):
        if v.count(".") > 1:
            raise ValueError(
                "Descrição com mais de uma frase. "
                "Se precisa de duas frases, o papel está difuso."
            )
        return v


# ============================================================
# 3. CENÁRIO SAI — Definindo os 5 papéis
# ============================================================

def criar_time_sai() -> list[PapelAgente]:
    """Cria o time completo do Sistema de Atendimento Inteligente."""

    triador = PapelAgente(
        nome="Triador",
        descrição_curta="Classifica tickets por categoria e urgência em menos de 2 segundos.",
        responsabilidade="Analisar o ticket do cliente, classificar por categoria "
                         "(técnico, comercial, financeiro) e atribuir nível de urgência (1-5).",
        inputs_esperados=[
            "Texto do ticket do cliente",
            "Histórico de tickets anteriores (se houver)",
        ],
        outputs_esperados=[
            "Categoria do ticket (técnico | comercial | financeiro)",
            "Nível de urgência (1-5)",
            "Resumo do problema em 1 linha",
        ],
        ferramentas=[
            Ferramenta(
                nome="ClassificadorTicket",
                categoria=CategoriaFerramenta.CLASSIFICAÇÃO,
                descrição="Classifica texto em categorias pré-definidas com confidence score.",
            ),
            Ferramenta(
                nome="BuscaHistórico",
                categoria=CategoriaFerramenta.BANCO_DADOS,
                descrição="Busca tickets anteriores do mesmo cliente por email ou ID.",
            ),
        ],
        especialização=Especialização.ESPECIALISTA,
        autonomia=NívelAutonomia.TOTAL,
        pode_escalonar_para="Supervisor",
    )

    especialista_tecnico = PapelAgente(
        nome="Especialista Técnico",
        descrição_curta="Resolve problemas técnicos consultando a base de conhecimento e logs.",
        responsabilidade="Diagnosticar o problema técnico, consultar documentação e logs, "
                         "e gerar uma solução passo-a-passo para o cliente.",
        inputs_esperados=[
            "Categoria: técnico (validado pelo Triador)",
            "Resumo do problema",
            "Contexto do cliente (plano, produto, histórico)",
        ],
        outputs_esperados=[
            "Diagnóstico do problema",
            "Solução passo-a-passo",
            "Confidence score (0-100)",
        ],
        ferramentas=[
            Ferramenta(
                nome="BuscaDocumentação",
                categoria=CategoriaFerramenta.BUSCA,
                descrição="Busca na base de conhecimento interna (RAG).",
            ),
            Ferramenta(
                nome="ConsultaLogs",
                categoria=CategoriaFerramenta.BANCO_DADOS,
                descrição="Consulta logs do sistema do cliente por período.",
            ),
        ],
        especialização=Especialização.ESPECIALISTA,
        autonomia=NívelAutonomia.PARCIAL,
        pode_escalonar_para="Supervisor",
    )

    especialista_comercial = PapelAgente(
        nome="Especialista Comercial",
        descrição_curta="Trata questões de vendas, pricing e upgrades com dados do CRM.",
        responsabilidade="Analisar a questão comercial, consultar CRM e tabelas de preço, "
                         "e gerar proposta ou resposta alinhada à política comercial.",
        inputs_esperados=[
            "Categoria: comercial (validado pelo Triador)",
            "Resumo da questão",
            "Dados do cliente no CRM (plano atual, histórico de compras)",
        ],
        outputs_esperados=[
            "Resposta à questão comercial",
            "Proposta de upgrade/desconto (se aplicável)",
            "Flag: precisa aprovação gerencial (sim/não)",
        ],
        ferramentas=[
            Ferramenta(
                nome="ConsultaCRM",
                categoria=CategoriaFerramenta.API_EXTERNA,
                descrição="Consulta dados do cliente no CRM via API.",
            ),
            Ferramenta(
                nome="TabelaPreços",
                categoria=CategoriaFerramenta.BANCO_DADOS,
                descrição="Consulta tabela de preços e políticas de desconto vigentes.",
            ),
        ],
        especialização=Especialização.ESPECIALISTA,
        autonomia=NívelAutonomia.PARCIAL,
        pode_escalonar_para="Supervisor",
    )

    redator = PapelAgente(
        nome="Redator de Resposta",
        descrição_curta="Transforma diagnósticos técnicos em respostas claras para o cliente.",
        responsabilidade="Receber o diagnóstico/proposta do especialista e redigir uma "
                         "resposta final em tom adequado, clara e acionável.",
        inputs_esperados=[
            "Diagnóstico ou proposta do especialista",
            "Tom desejado (formal, informal, urgente)",
            "Nome do cliente",
        ],
        outputs_esperados=[
            "Resposta final formatada para o cliente",
            "Resumo interno (1 linha para o log)",
        ],
        ferramentas=[
            Ferramenta(
                nome="TemplateRespostas",
                categoria=CategoriaFerramenta.GERAÇÃO_TEXTO,
                descrição="Templates de resposta por categoria e tom.",
            ),
        ],
        especialização=Especialização.ESPECIALISTA,
        autonomia=NívelAutonomia.TOTAL,
        pode_escalonar_para="Supervisor",
    )

    supervisor = PapelAgente(
        nome="Supervisor",
        descrição_curta="Coordena o time, monitora qualidade e escalona casos críticos.",
        responsabilidade="Monitorar o fluxo de atendimento, intervir quando confidence < 70, "
                         "aprovar respostas críticas e escalonar para humano quando necessário.",
        inputs_esperados=[
            "Status de cada agente no pipeline",
            "Métricas: tempo, confidence, categoria",
            "Alertas de escalonamento dos agentes",
        ],
        outputs_esperados=[
            "Decisão: aprovar, reprocessar ou escalonar para humano",
            "Relatório de atendimento (métricas consolidadas)",
        ],
        ferramentas=[
            Ferramenta(
                nome="PainelMétricas",
                categoria=CategoriaFerramenta.BANCO_DADOS,
                descrição="Dashboard com métricas em tempo real do pipeline.",
            ),
            Ferramenta(
                nome="NotificaçãoHumano",
                categoria=CategoriaFerramenta.NOTIFICAÇÃO,
                descrição="Envia alerta para atendente humano via Slack/email.",
            ),
        ],
        especialização=Especialização.HÍBRIDO,
        autonomia=NívelAutonomia.TOTAL,
        pode_escalonar_para=None,  # Supervisor é o topo — escalona para humano
    )

    return [triador, especialista_tecnico, especialista_comercial, redator, supervisor]


# ============================================================
# 4. VISUALIZAÇÃO — Output rico no terminal
# ============================================================

def exibir_papel(papel: PapelAgente) -> None:
    """Exibe um papel de agente formatado com rich."""
    cor_autonomia = {
        NívelAutonomia.TOTAL: "green",
        NívelAutonomia.PARCIAL: "yellow",
        NívelAutonomia.MÍNIMA: "red",
    }
    cor = cor_autonomia[papel.autonomia]

    # Tabela de ferramentas
    tools_text = ""
    for f in papel.ferramentas:
        tools_text += f"  🔧 {f.nome} ({f.categoria.value})\n"
        tools_text += f"     {f.descrição}\n"

    conteúdo = (
        f"[bold]Descrição:[/bold] {papel.descrição_curta}\n\n"
        f"[bold]Responsabilidade:[/bold]\n{papel.responsabilidade}\n\n"
        f"[bold]Inputs:[/bold]\n"
        + "\n".join(f"  → {i}" for i in papel.inputs_esperados)
        + f"\n\n[bold]Outputs:[/bold]\n"
        + "\n".join(f"  ← {o}" for o in papel.outputs_esperados)
        + f"\n\n[bold]Ferramentas ({len(papel.ferramentas)}/3):[/bold]\n{tools_text}"
        f"\n[bold]Especialização:[/bold] {papel.especialização.value}"
        f"\n[bold]Autonomia:[/bold] [{cor}]{papel.autonomia.value}[/{cor}]"
        f"\n[bold]Escalona para:[/bold] {papel.pode_escalonar_para or 'Humano (fim da cadeia)'}"
    )

    console.print(Panel(
        conteúdo,
        title=f"[bold white]🤖 {papel.nome}[/bold white]",
        border_style="blue",
        padding=(1, 2),
    ))


def exibir_resumo_time(time: list[PapelAgente]) -> None:
    """Exibe tabela resumo do time completo."""
    table = Table(title="📋 Time SAI — Resumo de Papéis", show_lines=True)
    table.add_column("Agente", style="bold white", width=22)
    table.add_column("Descrição", width=50)
    table.add_column("Tools", justify="center", width=8)
    table.add_column("Autonomia", justify="center", width=12)
    table.add_column("Escalona →", width=15)

    cor_autonomia = {
        NívelAutonomia.TOTAL: "green",
        NívelAutonomia.PARCIAL: "yellow",
        NívelAutonomia.MÍNIMA: "red",
    }

    for p in time:
        cor = cor_autonomia[p.autonomia]
        table.add_row(
            p.nome,
            p.descrição_curta,
            str(len(p.ferramentas)),
            Text(p.autonomia.value, style=cor),
            p.pode_escalonar_para or "Humano",
        )

    console.print()
    console.print(table)


# ============================================================
# 5. VALIDAÇÃO — Testar regras de negócio
# ============================================================

def demo_validação_falha():
    """Demonstra o que acontece quando as regras são violadas."""
    console.print("\n[bold red]═══ Demonstração: Violações de Regra ═══[/bold red]\n")

    # Teste 1: Muitas ferramentas
    console.print("[yellow]Teste 1:[/yellow] Agente com 4 ferramentas (máximo é 3)...")
    try:
        PapelAgente(
            nome="Agente Confuso",
            descrição_curta="Faz tudo e não faz nada direito.",
            responsabilidade="Tenta resolver tudo sozinho.",
            inputs_esperados=["Qualquer coisa"],
            outputs_esperados=["Algo"],
            ferramentas=[
                Ferramenta(nome=f"Tool{i}", categoria=CategoriaFerramenta.BUSCA, descrição=f"Tool {i}")
                for i in range(4)
            ],
        )
    except Exception as e:
        console.print(f"  [red]✗ REJEITADO:[/red] {e}\n")

    # Teste 2: Descrição com múltiplas frases
    console.print("[yellow]Teste 2:[/yellow] Descrição com 2 frases (papel difuso)...")
    try:
        PapelAgente(
            nome="Agente Difuso",
            descrição_curta="Classifica tickets. Também resolve problemas técnicos.",
            responsabilidade="Classificar e resolver.",
            inputs_esperados=["Ticket"],
            outputs_esperados=["Resposta"],
        )
    except Exception as e:
        console.print(f"  [red]✗ REJEITADO:[/red] {e}\n")

    # Teste 3: Papel válido
    console.print("[yellow]Teste 3:[/yellow] Papel bem definido (deve passar)...")
    try:
        papel = PapelAgente(
            nome="Analisador de Sentimento",
            descrição_curta="Detecta o tom emocional do ticket para priorizar atendimento.",
            responsabilidade="Analisar texto do ticket e classificar sentimento.",
            inputs_esperados=["Texto do ticket"],
            outputs_esperados=["Score de sentimento (-1 a 1)", "Emoção principal"],
            ferramentas=[
                Ferramenta(
                    nome="SentimentAnalyzer",
                    categoria=CategoriaFerramenta.CLASSIFICAÇÃO,
                    descrição="Classifica sentimento via modelo fine-tuned.",
                ),
            ],
            autonomia=NívelAutonomia.TOTAL,
        )
        console.print(f"  [green]✓ APROVADO:[/green] {papel.nome} — {papel.descrição_curta}\n")
    except Exception as e:
        console.print(f"  [red]✗ REJEITADO:[/red] {e}\n")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    console.print(Panel(
        "[bold]aula2 — Papéis de Agentes e Modelagem de Responsabilidades[/bold]\n"
        "Cenário: Sistema de Atendimento Inteligente (SAI)\n"
        "Arquivo: 01_agent_roles.py",
        border_style="cyan",
    ))

    # Criar e exibir o time completo
    time_sai = criar_time_sai()

    for papel in time_sai:
        exibir_papel(papel)

    exibir_resumo_time(time_sai)

    # Demonstrar validações
    demo_validação_falha()

    console.print("\n[dim]Regra de ouro: se a descrição precisa de mais de 1 frase, o papel está difuso.[/dim]")
