"""
CLI Chat Interface — async terminal loop that sends user input through the AI Robot system.
"""

import asyncio
import logging
import uuid

from rich.console import Console
from rich.prompt import Prompt

from core.event_bus import get_event_bus

logger = logging.getLogger("interface.chat")
console = Console()


class ChatInterface:
    """
    Interactive CLI chat loop.

    Publishes:  user.input     — {session_id, content, source}
    Subscribes: user.output    — {session_id, content}
    """

    def __init__(self) -> None:
        self.bus = get_event_bus()
        self.session_id = str(uuid.uuid4())[:8]
        self._response_event = asyncio.Event()
        self._last_response = ""

    async def start(self) -> None:
        await self.bus.subscribe("user.output", self._on_response)
        console.print("[bold cyan]🤖 AI Robot System — CLI Chat[/bold cyan]")
        console.print("[dim]Type your message and press Enter. Type 'quit' to exit.[/dim]\n")

        while True:
            try:
                user_input = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: input("You: ").strip()
                )
            except (EOFError, KeyboardInterrupt):
                console.print("\n[yellow]Exiting chat.[/yellow]")
                break

            if not user_input:
                continue

            if user_input.lower() in ("quit", "exit", "q"):
                console.print("[yellow]Goodbye![/yellow]")
                break

            self._response_event.clear()
            await self.bus.publish("user.input", {
                "session_id": self.session_id,
                "content": user_input,
                "source": "chat",
            })

            # Wait up to 90 seconds for a response
            try:
                await asyncio.wait_for(self._response_event.wait(), timeout=90.0)
                console.print(f"[bold green]Bot:[/bold green] {self._last_response}\n")
            except asyncio.TimeoutError:
                console.print("[red]Bot: (no response — timeout)[/red]\n")

    async def _on_response(self, data: dict) -> None:
        if data.get("session_id") == self.session_id:
            self._last_response = data.get("content", "")
            self._response_event.set()
