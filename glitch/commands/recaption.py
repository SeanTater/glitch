"""Re-caption existing photos."""

import asyncio
from pathlib import Path

from rich.console import Console

from ..caption import CaptionClient
from ..db import Database

console = Console()


async def run(path: str | None = None):
    """Re-caption existing photos (if model improves)."""
    console.print("\n[bold cyan]Re-captioning photos...[/bold cyan]\n")

    # Initialize database
    db = Database()

    if path:
        # Re-caption specific path
        console.print(f"[yellow]Re-captioning photos in: {path}[/yellow]")
        console.print("[dim]This feature is not yet implemented.[/dim]\n")
    else:
        # Re-caption all photos
        console.print("[yellow]Re-captioning all photos...[/yellow]")
        console.print("[dim]This feature is not yet implemented.[/dim]\n")

    db.close()

    console.print(
        "[dim]Tip: Use 'glitch add' to caption new photos or specific directories.[/dim]\n"
    )
