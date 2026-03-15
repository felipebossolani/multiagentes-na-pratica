"""
aula4 — Comunicação entre Agentes: Handoffs, Contratos e Contexto
Arquivo 01: Contratos de Handoff com Pydantic

Cenário: Sistema de Atendimento Inteligente (SAI)
Demonstra como modelar contratos tipados para handoffs entre agentes,
com validação automática, versionamento e outputs estruturados.

Execução: python aula4_comunicacao/01_handoff_contract.py
"""

import json
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

console = Console()


# ============================================================
# 1. CONTRATOS — Tipagem forte entre agentes
# ============================================================

class CategoriaTicket(str, Enum):
    TÉCNICO = "técnico"
    COMERCIAL = "comercial"
    FINANCEIRO = "financeiro"
    OUTRO = "outro"


class Urgência(int, Enum):
    BAIXA = 1
    MÉDIA = 2
    ALTA = 3
    CRÍTICA = 4
    EMERGÊNCIA = 5


# ---- Contrato: Triador → Especialista ----

class HandoffTriagemParaEspecialista(BaseModel):
    """
    Contrato v1: Triador → Especialista (Técnico ou Comercial)

    Este é o contrato que define o QUE o Triador passa para o Especialista.
    Tudo que não está aqui, o Especialista NÃO recebe.
    """
    # Metadata
    versão_contrato: str = "1.0"
    timestamp: datetime = Field(default_factory=datetime.now)
    ticket_id: str = Field(min_length=1)

    # Payload de classificação
    categoria: CategoriaTicket
    urgência: Urgência
    resumo_problema: str = Field(
        min_length=10,
        max_length=500,
        description="Resumo em 1-3 linhas. Deve ser autocontido."
    )
    texto_original: str = Field(
        max_length=2000,
        description="Texto original do cliente (limitado para controle de contexto)."
    )

    # Contexto mínimo (princípio do mínimo contexto necessário)
    cliente_id: str
    plano_cliente: Optional[str] = None
    tickets_anteriores: int = Field(
        default=0,
        ge=0,
        description="Quantidade de tickets anteriores (0 = novo cliente)."
    )

    # Confidence da triagem
    confidence: float = Field(
        ge=0.0, le=1.0,
        description="Confiança da classificação (0.0-1.0)."
    )

    @field_validator("resumo_problema")
    @classmethod
    def resumo_não_é_genérico(cls, v):
        palavras_genéricas = ["problema", "erro", "não funciona", "ajuda"]
        if v.strip().lower() in palavras_genéricas:
            raise ValueError(
                f"Resumo genérico demais: '{v}'. "
                "O resumo deve descrever o problema específico."
            )
        return v

    @model_validator(mode="after")
    def urgência_consistente_com_confidence(self):
        if self.urgência >= Urgência.CRÍTICA and self.confidence < 0.7:
            raise ValueError(
                f"Urgência {self.urgência.name} com confidence {self.confidence:.1%}. "
                "Tickets críticos com baixa confiança devem ser escalonados para humano."
            )
        return self


# ---- Contrato: Especialista → Redator ----

class HandoffEspecialistaParaRedator(BaseModel):
    """
    Contrato v1: Especialista → Redator

    O Especialista entrega o diagnóstico estruturado.
    O Redator transforma em resposta para o cliente.
    """
    versão_contrato: str = "1.0"
    timestamp: datetime = Field(default_factory=datetime.now)
    ticket_id: str

    # Diagnóstico
    diagnóstico: str = Field(
        min_length=20,
        description="Diagnóstico técnico do problema."
    )
    solução_proposta: str = Field(
        min_length=20,
        description="Solução passo-a-passo."
    )
    confidence: float = Field(ge=0.0, le=1.0)

    # Contexto para o Redator
    tom_sugerido: str = Field(
        default="profissional",
        description="Tom da resposta: profissional, empático, urgente."
    )
    nome_cliente: str
    categoria_original: CategoriaTicket

    # Flags
    requer_aprovação: bool = Field(
        default=False,
        description="Se True, resposta precisa de aprovação do Supervisor."
    )
    itens_ação: list[str] = Field(
        default_factory=list,
        description="Lista de ações que o cliente deve tomar."
    )


# ---- Contrato: Redator → Supervisor (resposta final) ----

class HandoffRespostaFinal(BaseModel):
    """
    Contrato v1: Redator → Supervisor (para aprovação) ou direto ao cliente.
    """
    versão_contrato: str = "1.0"
    timestamp: datetime = Field(default_factory=datetime.now)
    ticket_id: str

    resposta_cliente: str = Field(
        min_length=50,
        description="Texto final para o cliente."
    )
    resumo_interno: str = Field(
        max_length=200,
        description="Resumo de 1 linha para o log interno."
    )
    confidence_pipeline: float = Field(
        ge=0.0, le=1.0,
        description="Confidence acumulada do pipeline inteiro."
    )
    tempo_total_segundos: float = Field(ge=0)
    agentes_envolvidos: list[str]

    @field_validator("resposta_cliente")
    @classmethod
    def resposta_não_contém_termos_internos(cls, v):
        termos_proibidos = ["confidence", "pipeline", "agente", "handoff", "debug"]
        for termo in termos_proibidos:
            if termo.lower() in v.lower():
                raise ValueError(
                    f"Resposta contém termo interno '{termo}'. "
                    "A resposta ao cliente não deve expor detalhes de implementação."
                )
        return v


# ============================================================
# 2. SIMULAÇÃO — Pipeline completo com contratos
# ============================================================

def simular_pipeline():
    """Simula o pipeline SAI com handoffs tipados."""

    console.print("\n[bold cyan]═══ Simulação: Pipeline SAI com Contratos ═══[/bold cyan]\n")

    # Step 1: Triador classifica
    console.print("[bold]Step 1:[/bold] Triador classifica o ticket...\n")
    handoff_1 = HandoffTriagemParaEspecialista(
        ticket_id="SAI-2026-0042",
        categoria=CategoriaTicket.TÉCNICO,
        urgência=Urgência.ALTA,
        resumo_problema="Cliente não consegue acessar dashboard após atualização do plano Pro",
        texto_original=(
            "Oi, atualizei meu plano para Pro ontem mas quando tento acessar "
            "o dashboard aparece erro 403. Já tentei limpar cache e cookies. "
            "Preciso urgente porque tenho uma apresentação amanhã."
        ),
        cliente_id="CLI-8891",
        plano_cliente="Pro",
        tickets_anteriores=2,
        confidence=0.92,
    )

    console.print(Panel(
        Syntax(
            handoff_1.model_dump_json(indent=2),
            "json",
            theme="monokai",
        ),
        title="[green]✓ Handoff 1: Triador → Especialista Técnico[/green]",
        border_style="green",
    ))

    # Step 2: Especialista diagnostica
    console.print("[bold]Step 2:[/bold] Especialista Técnico diagnostica...\n")
    handoff_2 = HandoffEspecialistaParaRedator(
        ticket_id="SAI-2026-0042",
        diagnóstico=(
            "Erro 403 causado por cache de permissões do plano anterior. "
            "O sistema de billing atualizou o plano mas o API gateway mantém "
            "o token de sessão com as permissões do plano Free por até 24h."
        ),
        solução_proposta=(
            "1. Revogar sessão atual via painel admin\n"
            "2. Cliente faz logout e login novamente\n"
            "3. Se persistir, escalar para equipe de billing"
        ),
        confidence=0.88,
        tom_sugerido="empático",
        nome_cliente="Marina",
        categoria_original=CategoriaTicket.TÉCNICO,
        requer_aprovação=False,
        itens_ação=["Fazer logout", "Fazer login novamente", "Reportar se persistir"],
    )

    console.print(Panel(
        Syntax(
            handoff_2.model_dump_json(indent=2),
            "json",
            theme="monokai",
        ),
        title="[green]✓ Handoff 2: Especialista → Redator[/green]",
        border_style="green",
    ))

    # Step 3: Redator gera resposta
    console.print("[bold]Step 3:[/bold] Redator gera resposta final...\n")
    handoff_3 = HandoffRespostaFinal(
        ticket_id="SAI-2026-0042",
        resposta_cliente=(
            "Oi Marina! 👋\n\n"
            "Entendo a urgência — já identifiquei o que está acontecendo. "
            "O erro 403 é causado por um cache de permissões que ainda "
            "reflete o plano anterior. A solução é simples:\n\n"
            "1. Faça logout da sua conta\n"
            "2. Faça login novamente\n"
            "3. O dashboard Pro deve funcionar normalmente\n\n"
            "Se o problema persistir após esses passos, me avise que "
            "escalo para a equipe especializada.\n\n"
            "Boa sorte na apresentação de amanhã! 🚀"
        ),
        resumo_interno="Erro 403 pós-upgrade: cache de permissões. Solução: re-login.",
        confidence_pipeline=0.81,  # 0.92 * 0.88
        tempo_total_segundos=4.2,
        agentes_envolvidos=["Triador", "Especialista Técnico", "Redator"],
    )

    console.print(Panel(
        Syntax(
            handoff_3.model_dump_json(indent=2),
            "json",
            theme="monokai",
        ),
        title="[green]✓ Handoff 3: Redator → Resposta Final[/green]",
        border_style="green",
    ))

    # Resumo do pipeline
    table = Table(title="📊 Resumo do Pipeline", show_lines=True)
    table.add_column("Etapa", style="bold", width=30)
    table.add_column("Contrato", width=35)
    table.add_column("Confidence", justify="center", width=12)
    table.add_row("Triador → Esp. Técnico", "HandoffTriagemParaEspecialista", f"{handoff_1.confidence:.0%}")
    table.add_row("Esp. Técnico → Redator", "HandoffEspecialistaParaRedator", f"{handoff_2.confidence:.0%}")
    table.add_row("Redator → Cliente", "HandoffRespostaFinal", f"{handoff_3.confidence_pipeline:.0%}")
    console.print(table)

    return handoff_1, handoff_2, handoff_3


# ============================================================
# 3. DEMONSTRAÇÃO — Validações que falham
# ============================================================

def demo_validações():
    """Demonstra contratos que falham na validação."""

    console.print("\n[bold red]═══ Demonstração: Contratos Inválidos ═══[/bold red]\n")

    # Teste 1: Resumo genérico
    console.print("[yellow]Teste 1:[/yellow] Resumo genérico demais...")
    try:
        HandoffTriagemParaEspecialista(
            ticket_id="SAI-2026-0043",
            categoria=CategoriaTicket.TÉCNICO,
            urgência=Urgência.MÉDIA,
            resumo_problema="não funciona",
            texto_original="Meu sistema não funciona, me ajudem por favor!",
            cliente_id="CLI-1234",
            confidence=0.85,
        )
    except Exception as e:
        console.print(f"  [red]✗ REJEITADO:[/red] {e}\n")

    # Teste 2: Urgência crítica com baixa confiança
    console.print("[yellow]Teste 2:[/yellow] Urgência EMERGÊNCIA com confidence 0.4...")
    try:
        HandoffTriagemParaEspecialista(
            ticket_id="SAI-2026-0044",
            categoria=CategoriaTicket.TÉCNICO,
            urgência=Urgência.EMERGÊNCIA,
            resumo_problema="Sistema completamente fora do ar desde as 3h da manhã",
            texto_original="URGENTE: Todo o sistema caiu!!!",
            cliente_id="CLI-5678",
            confidence=0.4,
        )
    except Exception as e:
        console.print(f"  [red]✗ REJEITADO:[/red] {e}\n")

    # Teste 3: Resposta com termos internos
    console.print("[yellow]Teste 3:[/yellow] Resposta que expõe termos internos ao cliente...")
    try:
        HandoffRespostaFinal(
            ticket_id="SAI-2026-0045",
            resposta_cliente=(
                "Olá! O pipeline de agentes detectou seu problema com confidence "
                "de 0.88. O handoff entre nosso agente Triador e o Especialista "
                "identificou que o erro é de cache."
            ),
            resumo_interno="Teste de termos proibidos.",
            confidence_pipeline=0.88,
            tempo_total_segundos=3.5,
            agentes_envolvidos=["Triador", "Especialista"],
        )
    except Exception as e:
        console.print(f"  [red]✗ REJEITADO:[/red] {e}\n")

    # Teste 4: Contrato válido
    console.print("[yellow]Teste 4:[/yellow] Contrato válido (deve passar)...")
    try:
        h = HandoffTriagemParaEspecialista(
            ticket_id="SAI-2026-0046",
            categoria=CategoriaTicket.COMERCIAL,
            urgência=Urgência.MÉDIA,
            resumo_problema="Cliente quer entender diferença entre plano Pro e Enterprise",
            texto_original="Quais as vantagens do Enterprise sobre o Pro? Estou avaliando upgrade.",
            cliente_id="CLI-9012",
            plano_cliente="Pro",
            tickets_anteriores=0,
            confidence=0.95,
        )
        console.print(f"  [green]✓ APROVADO:[/green] Ticket {h.ticket_id} → {h.categoria.value}\n")
    except Exception as e:
        console.print(f"  [red]✗ REJEITADO:[/red] {e}\n")


# ============================================================
# 4. VERSIONAMENTO — Evolução de contratos
# ============================================================

def demo_versionamento():
    """Demonstra como evoluir contratos sem quebrar."""

    console.print("\n[bold cyan]═══ Versionamento de Contratos ═══[/bold cyan]\n")

    # v1: contrato original
    class HandoffTriagemV1(BaseModel):
        versão: str = "1.0"
        ticket_id: str
        categoria: CategoriaTicket
        urgência: Urgência
        resumo: str

    # v1.1: campo adicionado com default (backward compatible)
    class HandoffTriagemV1_1(BaseModel):
        versão: str = "1.1"
        ticket_id: str
        categoria: CategoriaTicket
        urgência: Urgência
        resumo: str
        idioma: str = "pt-BR"  # Novo campo COM default = não quebra

    # Testar: dados v1 funcionam no schema v1.1
    dados_v1 = {
        "ticket_id": "SAI-001",
        "categoria": "técnico",
        "urgência": 3,
        "resumo": "Erro ao exportar relatório em PDF",
    }

    console.print("[bold]Dados enviados (v1, sem campo 'idioma'):[/bold]")
    console.print(Syntax(json.dumps(dados_v1, indent=2, ensure_ascii=False), "json", theme="monokai"))

    resultado = HandoffTriagemV1_1(**dados_v1)
    console.print(f"\n[green]✓ Schema v1.1 aceita dados v1.[/green]")
    console.print(f"  Campo 'idioma' assumiu default: [bold]{resultado.idioma}[/bold]")

    console.print(
        "\n[dim]Regra de ouro do versionamento: novos campos SEMPRE com default. "
        "Campos removidos: deprecar primeiro, remover na versão seguinte.[/dim]"
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    console.print(Panel(
        "[bold]aula4 — Contratos de Handoff com Pydantic[/bold]\n"
        "Cenário: Sistema de Atendimento Inteligente (SAI)\n"
        "Arquivo: 01_handoff_contract.py",
        border_style="cyan",
    ))

    simular_pipeline()
    demo_validações()
    demo_versionamento()

    console.print(
        "\n[dim]Cada handoff é um contrato explícito. "
        "Se não está no contrato, não é transferido.[/dim]"
    )
