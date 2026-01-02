"""List known people and face counts."""

from rich.console import Console
from rich.table import Table

from ..db import Database

console = Console()


def run(limit: int | None = None) -> None:
    """List people with face counts."""
    console.print("\n[bold cyan]Known People[/bold cyan]\n")

    db = Database()
    db.initialize()

    people = db.get_people_summary()
    if limit is not None:
        people = people[:limit]

    if len(people) == 0:
        console.print("[yellow]No people found. Import Digikam faces to seed labels.[/yellow]\n")
        db.close()
        return

    table = Table(show_header=True, header_style="bold")
    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Faces", style="green", justify="right")
    table.add_column("Digikam", style="magenta", justify="right")
    table.add_column("Matched", style="white", justify="right")

    for person in people:
        face_count = person["face_count"]
        digikam_faces = person["digikam_faces"]
        matched_faces = face_count - digikam_faces
        table.add_row(
            person["name"],
            str(face_count),
            str(digikam_faces),
            str(matched_faces),
        )

    console.print(table)
    console.print()
    db.close()
