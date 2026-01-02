"""Show database statistics."""

from rich.console import Console
from rich.table import Table

from ..db import Database

console = Console()


def run():
    """Show database statistics."""
    console.print("\n[bold cyan]Glitch Database Status[/bold cyan]\n")

    # Initialize database
    db = Database()
    db.initialize()

    # Get stats
    stats = db.get_stats()

    # Create stats table
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="bold green", justify="right")

    table.add_row("Total photos", str(stats["total_photos"]))
    table.add_row("Captioned photos", str(stats["captioned_photos"]))
    table.add_row("Total people", str(stats["total_people"]))
    table.add_row("Total faces", str(stats["total_faces"]))
    table.add_row("  - From Digikam", str(stats["digikam_faces"]))
    table.add_row("  - Unknown faces", str(stats["unknown_faces"]))

    console.print(table)
    console.print()

    # Get top people with most faces
    conn = db.connect()
    cursor = conn.execute("""
        SELECT p.name, COUNT(f.id) as face_count
        FROM people p
        JOIN faces f ON f.person_id = p.id
        GROUP BY p.name
        ORDER BY face_count DESC
        LIMIT 10
    """)

    top_people = cursor.fetchall()

    if len(top_people) > 0:
        console.print("[bold]Top 10 People by Face Count:[/bold]\n")
        people_table = Table(show_header=False, box=None, padding=(0, 2))
        people_table.add_column("Name", style="cyan")
        people_table.add_column("Faces", style="green", justify="right")

        for row in top_people:
            people_table.add_row(row["name"], str(row["face_count"]))

        console.print(people_table)
        console.print()

    db.close()
