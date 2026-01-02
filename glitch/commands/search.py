"""Search photos by caption, objects, people, etc."""

from rich.console import Console
from rich.table import Table

from ..db import Database

console = Console()


def run(query: str):
    """Search photos using FTS5."""
    console.print(f"\n[bold cyan]Searching for: {query}[/bold cyan]\n")

    # Initialize database
    db = Database()

    # Search
    results = db.search_captions(query, limit=50)

    if len(results) == 0:
        console.print("[yellow]No photos found matching your query.[/yellow]\n")
        db.close()
        return

    # Display results in a table
    table = Table(title=f"Found {len(results)} photos", show_lines=True)

    table.add_column("Path", style="cyan", no_wrap=False, ratio=2)
    table.add_column("Date", style="green")
    table.add_column("Caption", style="white", ratio=3)
    table.add_column("People", style="magenta")

    for result in results:
        path = result["file_path"]
        date = result["date_taken"] or "Unknown"
        caption = result["caption"]
        people = result["people"] or ""

        # Truncate long captions
        if len(caption) > 100:
            caption = caption[:97] + "..."

        table.add_row(path, date, caption, people)

    console.print(table)
    console.print()

    db.close()
