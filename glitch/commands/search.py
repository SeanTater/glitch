"""Search photos by caption, objects, people, etc."""

from rich.console import Console
from rich.table import Table

from ..db import Database

console = Console()


def run(query: str | None, person: str | None, limit: int) -> None:
    """Search photos using FTS5 or by person name."""
    if person:
        console.print(f"\n[bold cyan]Searching for person: {person}[/bold cyan]\n")
    elif query:
        console.print(f"\n[bold cyan]Searching for: {query}[/bold cyan]\n")
    else:
        console.print("[red]Provide a query or --person name to search.[/red]\n")
        return

    # Initialize database
    db = Database()
    db.initialize()

    # Search
    if person:
        results = db.search_by_person(person, limit=limit)
    else:
        results = db.search_captions(query or "", limit=limit)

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
        caption = result["caption"] or ""
        people = result["people"] or ""

        # Truncate long captions
        if len(caption) > 100:
            caption = caption[:97] + "..."

        table.add_row(path, date, caption, people)

    console.print(table)
    console.print()

    db.close()
