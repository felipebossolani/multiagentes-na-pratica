"""
aula5 — Estado em Sistemas Multi-Agente e Topologias
Arquivo 03: Idempotência e Deduplicação de Ações

Cenário: Sistema de Atendimento Inteligente (SAI)
Demonstra por que idempotência é crítica em sistemas multi-agente
e como implementar deduplicação para ações com efeito colateral.

Execução: python aula5_estado/03_idempotency.py
"""

import hashlib
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


# ============================================================
# 1. O PROBLEMA — Sem idempotência
# ============================================================

class AçãoSemProtecão(BaseModel):
    """Ação sem proteção contra duplicação."""
    tipo: str
    payload: dict[str, Any]


def simular_sem_idempotência():
    """Mostra o que acontece quando retry executa ação duplicada."""
    console.print("\n[bold red]═══ Cenário: SEM Idempotência ═══[/bold red]\n")

    ações_executadas: list[str] = []

    def enviar_email(destinatário: str, assunto: str) -> str:
        """Simula envio de email — SEM proteção."""
        ações_executadas.append(f"Email → {destinatário}: {assunto}")
        return "enviado"

    # Simular: Redator envia resposta, mas timeout na confirmação.
    # O retry reexecuta a ação.
    console.print("[bold]Situação:[/bold] Redator envia resposta ao cliente.")
    console.print("[yellow]Timeout na confirmação → retry reexecuta.[/yellow]\n")

    # Tentativa 1
    enviar_email("marina@empresa.com", "Re: Problema no dashboard")
    console.print("  Tentativa 1: [green]email enviado[/green]")

    # Timeout! Retry...
    console.print("  [yellow]⏰ Timeout na confirmação...[/yellow]")
    console.print("  [yellow]🔄 Retry executando...[/yellow]")

    # Tentativa 2 — email duplicado!
    enviar_email("marina@empresa.com", "Re: Problema no dashboard")
    console.print("  Tentativa 2: [green]email enviado[/green]")

    # Tentativa 3 — mais um duplicado!
    console.print("  [yellow]⏰ Timeout novamente...[/yellow]")
    enviar_email("marina@empresa.com", "Re: Problema no dashboard")
    console.print("  Tentativa 3: [green]email enviado[/green]")

    console.print(
        f"\n[red]❌ RESULTADO: {len(ações_executadas)} emails enviados "
        f"para o mesmo cliente![/red]"
    )
    for i, ação in enumerate(ações_executadas, 1):
        console.print(f"  {i}. {ação}")

    console.print(
        "\n[red]O cliente recebeu 3 emails idênticos. "
        "Nada profissional.[/red]\n"
    )


# ============================================================
# 2. A SOLUÇÃO — Idempotência com deduplicação
# ============================================================

class IdempotencyStore(BaseModel):
    """Store de chaves de idempotência."""
    registros: dict[str, dict] = Field(default_factory=dict)

    def gerar_chave(self, tipo_ação: str, payload: dict) -> str:
        """Gera chave única baseada no tipo + payload."""
        conteúdo = f"{tipo_ação}:{sorted(payload.items())}"
        return hashlib.sha256(conteúdo.encode()).hexdigest()[:12]

    def já_executada(self, chave: str) -> bool:
        return chave in self.registros

    def registrar(self, chave: str, resultado: Any) -> None:
        self.registros[chave] = {
            "resultado": resultado,
            "timestamp": datetime.now().isoformat(),
            "acessos": 1,
        }

    def obter_resultado(self, chave: str) -> Optional[Any]:
        if chave in self.registros:
            self.registros[chave]["acessos"] += 1
            return self.registros[chave]["resultado"]
        return None


class AçãoIdempotente(BaseModel):
    """Executor de ações com proteção de idempotência."""
    store: IdempotencyStore = Field(default_factory=IdempotencyStore)
    log: list[str] = Field(default_factory=list)

    def executar(
        self,
        tipo: str,
        payload: dict,
        função: Any,
    ) -> tuple[Any, bool]:
        """
        Executa ação de forma idempotente.
        Retorna (resultado, é_duplicata).
        """
        chave = self.store.gerar_chave(tipo, payload)

        if self.store.já_executada(chave):
            resultado = self.store.obter_resultado(chave)
            self.log.append(
                f"⏭️  SKIP (duplicata): {tipo} | chave={chave} | "
                f"retornando resultado anterior"
            )
            return resultado, True

        # Primeira execução
        resultado = função(**payload)
        self.store.registrar(chave, resultado)
        self.log.append(
            f"✅ EXECUTOU: {tipo} | chave={chave}"
        )
        return resultado, False


def simular_com_idempotência():
    """Mostra a mesma situação COM proteção de idempotência."""
    console.print("\n[bold green]═══ Cenário: COM Idempotência ═══[/bold green]\n")

    executor = AçãoIdempotente()
    emails_reais: list[str] = []

    def enviar_email(destinatário: str, assunto: str) -> str:
        emails_reais.append(f"Email → {destinatário}: {assunto}")
        return f"msg_id_12345"

    console.print("[bold]Mesma situação:[/bold] Redator envia resposta, timeout, retry.\n")

    payload = {
        "destinatário": "marina@empresa.com",
        "assunto": "Re: Problema no dashboard",
    }

    # Tentativa 1
    resultado, duplicata = executor.executar("enviar_email", payload, enviar_email)
    console.print(f"  Tentativa 1: [green]executou → {resultado}[/green]")

    # Timeout + retry
    console.print("  [yellow]⏰ Timeout na confirmação...[/yellow]")
    console.print("  [yellow]🔄 Retry executando...[/yellow]")

    resultado, duplicata = executor.executar("enviar_email", payload, enviar_email)
    console.print(
        f"  Tentativa 2: [yellow]duplicata detectada → retornou {resultado} "
        f"(sem reenviar)[/yellow]"
    )

    # Mais um retry
    console.print("  [yellow]⏰ Timeout novamente...[/yellow]")
    resultado, duplicata = executor.executar("enviar_email", payload, enviar_email)
    console.print(
        f"  Tentativa 3: [yellow]duplicata detectada → retornou {resultado} "
        f"(sem reenviar)[/yellow]"
    )

    console.print(
        f"\n[green]✅ RESULTADO: {len(emails_reais)} email enviado "
        f"(apesar de 3 tentativas)[/green]"
    )

    # Log do executor
    console.print(Panel(
        "\n".join(executor.log),
        title="📋 Log de Idempotência",
        border_style="green",
    ))

    # Store interno
    table = Table(title="🔑 Idempotency Store", show_lines=True)
    table.add_column("Chave", width=15)
    table.add_column("Resultado", width=20)
    table.add_column("Acessos", justify="center", width=10)
    table.add_column("Timestamp", width=25)

    for chave, dados in executor.store.registros.items():
        table.add_row(
            chave,
            str(dados["resultado"]),
            str(dados["acessos"]),
            dados["timestamp"][:19],
        )
    console.print(table)


# ============================================================
# 3. EXEMPLOS DE AÇÕES QUE PRECISAM DE IDEMPOTÊNCIA
# ============================================================

def exibir_guia():
    """Guia: quais ações precisam de idempotência."""
    console.print("\n[bold cyan]═══ Guia: Quais Ações Precisam de Idempotência? ═══[/bold cyan]\n")

    table = Table(title="📋 Classificação de Ações", show_lines=True)
    table.add_column("Ação", style="bold", width=30)
    table.add_column("Efeito Colateral?", justify="center", width=18)
    table.add_column("Precisa Idempotência?", justify="center", width=20)
    table.add_column("Exemplo", width=30)

    ações = [
        ("Enviar email", "Sim", "SIM", "Resposta ao cliente"),
        ("Criar registro no CRM", "Sim", "SIM", "Novo ticket"),
        ("Chamar API de pagamento", "Sim", "SIM", "Processar reembolso"),
        ("Enviar notificação Slack", "Sim", "SIM", "Alerta de escalonamento"),
        ("Classificar texto", "Não", "Não", "Triagem de ticket"),
        ("Gerar relatório", "Não", "Não", "Análise de sentimento"),
        ("Consultar banco (leitura)", "Não", "Não", "Buscar histórico"),
        ("Atualizar status", "Sim", "SIM (ou upsert)", "Marcar ticket resolvido"),
    ]

    for ação, efeito, idemp, exemplo in ações:
        cor_efeito = "red" if efeito == "Sim" else "green"
        cor_idemp = "red" if "SIM" in idemp else "green"
        table.add_row(
            ação,
            f"[{cor_efeito}]{efeito}[/{cor_efeito}]",
            f"[{cor_idemp}]{idemp}[/{cor_idemp}]",
            exemplo,
        )

    console.print(table)
    console.print(Panel(
        "[bold]Regra simples:[/bold]\n\n"
        "Se a ação tem EFEITO COLATERAL (muda algo no mundo externo),\n"
        "ela PRECISA de idempotência.\n\n"
        "Se é só leitura ou computação pura, retry é seguro.",
        border_style="cyan",
    ))


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    console.print(Panel(
        "[bold]aula5 — Idempotência e Deduplicação[/bold]\n"
        "Cenário: Sistema de Atendimento Inteligente (SAI)\n"
        "Arquivo: 03_idempotency.py",
        border_style="cyan",
    ))

    simular_sem_idempotência()
    simular_com_idempotência()
    exibir_guia()

    console.print(
        "\n[dim]Idempotência é chato de implementar. "
        "Mas é o que separa um sistema confiável de um sistema embaraçoso.[/dim]"
    )
