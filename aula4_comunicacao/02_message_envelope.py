"""
aula4 — Comunicação entre Agentes: Handoffs, Contratos e Contexto
Arquivo 02: Envelope de Mensagem com Rastreabilidade

Cenário: Sistema de Atendimento Inteligente (SAI)
Demonstra o padrão de envelope de mensagem com header (metadata)
e body (payload), incluindo correlation_id para rastreabilidade end-to-end.

Execução: python aula4_comunicacao/02_message_envelope.py
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.tree import Tree

console = Console()


# ============================================================
# 1. ENVELOPE — Header + Body
# ============================================================

class Protocolo(str, Enum):
    REQUEST_RESPONSE = "request-response"
    PUB_SUB = "pub-sub"
    EVENT_DRIVEN = "event-driven"


class MessageHeader(BaseModel):
    """
    Header do envelope — metadata de rastreabilidade.
    SEMPRE presente, independente do conteúdo.
    """
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    correlation_id: str = Field(
        description="ID único que rastreia toda a cadeia de handoffs. "
                    "Gerado uma vez pelo primeiro agente, propagado por todos."
    )
    timestamp: datetime = Field(default_factory=datetime.now)
    source_agent: str
    target_agent: str
    protocolo: Protocolo = Protocolo.REQUEST_RESPONSE
    versão_contrato: str = "1.0"
    ttl_seconds: Optional[int] = Field(
        default=300,
        description="Time-to-live: mensagem expira após N segundos."
    )
    retry_count: int = Field(default=0, ge=0)
    parent_message_id: Optional[str] = Field(
        default=None,
        description="ID da mensagem que originou esta (para tracking de cadeia)."
    )


class MessageEnvelope(BaseModel):
    """
    Envelope completo: header (quem, quando, pra quem) + body (o quê).
    Padrão inspirado em CloudEvents / AsyncAPI.
    """
    header: MessageHeader
    body: dict[str, Any] = Field(
        description="Payload da mensagem. Estrutura definida pelo contrato."
    )

    def criar_resposta(self, source_agent: str, target_agent: str, body: dict) -> "MessageEnvelope":
        """Cria uma mensagem de resposta mantendo o correlation_id."""
        return MessageEnvelope(
            header=MessageHeader(
                correlation_id=self.header.correlation_id,  # Propaga!
                source_agent=source_agent,
                target_agent=target_agent,
                parent_message_id=self.header.message_id,
            ),
            body=body,
        )


# ============================================================
# 2. SIMULAÇÃO — Cadeia de mensagens do SAI
# ============================================================

def simular_cadeia_mensagens():
    """Simula a cadeia completa de mensagens do pipeline SAI."""

    console.print("\n[bold cyan]═══ Cadeia de Mensagens com Rastreabilidade ═══[/bold cyan]\n")

    # Gerar correlation_id único para toda a cadeia
    correlation_id = f"SAI-{str(uuid.uuid4())[:8]}"
    console.print(f"[bold]Correlation ID:[/bold] [yellow]{correlation_id}[/yellow]")
    console.print("[dim]Este ID será propagado por TODOS os handoffs da cadeia.\n[/dim]")

    mensagens: list[MessageEnvelope] = []

    # Mensagem 1: Cliente → Triador (evento de entrada)
    msg_1 = MessageEnvelope(
        header=MessageHeader(
            correlation_id=correlation_id,
            source_agent="Gateway",
            target_agent="Triador",
            protocolo=Protocolo.EVENT_DRIVEN,
        ),
        body={
            "ticket_id": "SAI-2026-0042",
            "texto": "Não consigo acessar o dashboard após upgrade pro Pro",
            "cliente_id": "CLI-8891",
            "canal": "chat",
        },
    )
    mensagens.append(msg_1)

    # Mensagem 2: Triador → Especialista Técnico
    msg_2 = msg_1.criar_resposta(
        source_agent="Triador",
        target_agent="Especialista Técnico",
        body={
            "ticket_id": "SAI-2026-0042",
            "categoria": "técnico",
            "urgência": 3,
            "resumo": "Erro 403 no dashboard após upgrade para plano Pro",
            "confidence": 0.92,
        },
    )
    mensagens.append(msg_2)

    # Mensagem 3: Triador → Supervisor (notificação)
    msg_3 = msg_1.criar_resposta(
        source_agent="Triador",
        target_agent="Supervisor",
        body={
            "evento": "ticket_classificado",
            "ticket_id": "SAI-2026-0042",
            "urgência": 3,
            "roteado_para": "Especialista Técnico",
        },
    )
    msg_3.header.protocolo = Protocolo.PUB_SUB  # Notificação, não espera resposta
    mensagens.append(msg_3)

    # Mensagem 4: Especialista → Redator
    msg_4 = msg_2.criar_resposta(
        source_agent="Especialista Técnico",
        target_agent="Redator",
        body={
            "ticket_id": "SAI-2026-0042",
            "diagnóstico": "Cache de permissões do plano anterior",
            "solução": "Re-login para renovar token de sessão",
            "confidence": 0.88,
            "tom_sugerido": "empático",
        },
    )
    mensagens.append(msg_4)

    # Mensagem 5: Redator → Gateway (resposta final)
    msg_5 = msg_4.criar_resposta(
        source_agent="Redator",
        target_agent="Gateway",
        body={
            "ticket_id": "SAI-2026-0042",
            "resposta": "Oi Marina! O erro 403 é por cache de permissões...",
            "resumo_interno": "Erro 403 pós-upgrade: cache. Solução: re-login.",
            "confidence_pipeline": 0.81,
        },
    )
    mensagens.append(msg_5)

    # Exibir cada mensagem
    for i, msg in enumerate(mensagens, 1):
        protocolo_cor = {
            Protocolo.REQUEST_RESPONSE: "blue",
            Protocolo.PUB_SUB: "purple",
            Protocolo.EVENT_DRIVEN: "green",
        }
        cor = protocolo_cor[msg.header.protocolo]

        console.print(Panel(
            Syntax(
                msg.model_dump_json(indent=2),
                "json",
                theme="monokai",
            ),
            title=(
                f"[{cor}]Msg {i}: {msg.header.source_agent} → {msg.header.target_agent} "
                f"[{msg.header.protocolo.value}][/{cor}]"
            ),
            border_style=cor,
        ))

    return mensagens


# ============================================================
# 3. VISUALIZAÇÃO — Trace tree
# ============================================================

def exibir_trace(mensagens: list[MessageEnvelope]):
    """Exibe a cadeia de mensagens como árvore de trace."""

    console.print("\n[bold cyan]═══ Trace Tree ═══[/bold cyan]\n")

    correlation_id = mensagens[0].header.correlation_id
    tree = Tree(f"[bold yellow]🔗 {correlation_id}[/bold yellow]")

    # Indexar por message_id
    por_id = {m.header.message_id: m for m in mensagens}

    # Encontrar raiz (sem parent)
    raízes = [m for m in mensagens if m.header.parent_message_id is None]

    def adicionar_filhos(node, parent_id):
        filhos = [
            m for m in mensagens
            if m.header.parent_message_id == parent_id
        ]
        for filho in filhos:
            protocolo = filho.header.protocolo.value
            label = (
                f"[bold]{filho.header.source_agent}[/bold] → "
                f"[bold]{filho.header.target_agent}[/bold] "
                f"[dim]({protocolo})[/dim] "
                f"[dim]msg_id={filho.header.message_id}[/dim]"
            )
            child_node = node.add(label)
            adicionar_filhos(child_node, filho.header.message_id)

    for raiz in raízes:
        root_label = (
            f"[bold]{raiz.header.source_agent}[/bold] → "
            f"[bold]{raiz.header.target_agent}[/bold] "
            f"[dim]({raiz.header.protocolo.value})[/dim] "
            f"[dim]msg_id={raiz.header.message_id}[/dim]"
        )
        root_node = tree.add(root_label)
        adicionar_filhos(root_node, raiz.header.message_id)

    console.print(tree)


def exibir_tabela_resumo(mensagens: list[MessageEnvelope]):
    """Tabela resumo da cadeia."""

    table = Table(title="📊 Resumo da Cadeia", show_lines=True)
    table.add_column("#", justify="center", width=4)
    table.add_column("De → Para", width=30)
    table.add_column("Protocolo", width=18)
    table.add_column("msg_id", width=10)
    table.add_column("parent", width=10)
    table.add_column("correlation_id", width=12)

    for i, msg in enumerate(mensagens, 1):
        table.add_row(
            str(i),
            f"{msg.header.source_agent} → {msg.header.target_agent}",
            msg.header.protocolo.value,
            msg.header.message_id,
            msg.header.parent_message_id or "—",
            msg.header.correlation_id,
        )

    console.print(table)
    console.print(
        "\n[dim]Correlation ID é o mesmo em todas as mensagens. "
        "É assim que você rastreia uma requisição end-to-end.[/dim]"
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    console.print(Panel(
        "[bold]aula4 — Envelope de Mensagem com Rastreabilidade[/bold]\n"
        "Cenário: Sistema de Atendimento Inteligente (SAI)\n"
        "Arquivo: 02_message_envelope.py",
        border_style="cyan",
    ))

    mensagens = simular_cadeia_mensagens()
    exibir_trace(mensagens)
    exibir_tabela_resumo(mensagens)
