"""Organize existing photos by date without captioning."""

from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from ..config import get_photos_dir
from ..db import Database
from ..exif import extract_exif
from ..organize import organize_photo

console = Console()


def run(dry_run: bool = False):
    """Organize existing photos into date-based directory structure.

    This command reorganizes photos WITHOUT captioning them (much faster).
    Use 'glitch add' if you want to caption photos as well.
    """
    photos_dir = get_photos_dir()

    console.print(f"\n[bold cyan]Organizing photos in {photos_dir}...[/bold cyan]\n")

    if dry_run:
        console.print("[yellow]DRY RUN MODE - No files will be moved[/yellow]\n")

    # Find all photos (excluding already organized ones)
    console.print("[dim]Finding photos to organize...[/dim]")

    photo_patterns = ["**/*.jpg", "**/*.jpeg", "**/*.JPG", "**/*.JPEG"]
    all_photos = []

    for pattern in photo_patterns:
        all_photos.extend(photos_dir.glob(pattern))

    # Exclude photos already in organized/
    organized_dir = photos_dir / "organized"
    photos_to_organize = [
        p for p in all_photos
        if not str(p).startswith(str(organized_dir))
    ]

    if len(photos_to_organize) == 0:
        console.print("[yellow]No photos found to organize (or all already organized)[/yellow]\n")
        return

    console.print(f"[green]Found {len(photos_to_organize)} photos to organize[/green]\n")

    # Initialize database for path updates
    db = Database()
    db.initialize()

    # Organize photos
    moved_count = 0
    skipped_count = 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console,
    ) as progress:
        task = progress.add_task(
            f"{'[DRY RUN] ' if dry_run else ''}Organizing photos...",
            total=len(photos_to_organize)
        )

        for photo_path in photos_to_organize:
            try:
                # Extract EXIF date
                exif_data = extract_exif(photo_path)

                if dry_run:
                    # Just show what would happen
                    if exif_data["date_taken"]:
                        date_str = exif_data["date_taken"].strftime("%Y-%m-%d")
                        new_path = organized_dir / str(exif_data["date_taken"].year) / date_str / photo_path.name
                        if progress.tasks[task].completed < 10:  # Show first 10
                            console.print(f"[dim]Would move: {photo_path.name} → {new_path.relative_to(photos_dir)}[/dim]")
                    moved_count += 1
                else:
                    # Actually organize the photo
                    new_path = organize_photo(photo_path, exif_data["date_taken"])

                    # Update database if photo exists there
                    # (This will update the file_path for existing records)
                    conn = db.connect()
                    conn.execute(
                        "UPDATE photos SET file_path = ? WHERE file_path = ?",
                        (str(new_path), str(photo_path))
                    )
                    conn.commit()

                    moved_count += 1

            except Exception as e:
                console.print(f"[red]Error organizing {photo_path.name}: {e}[/red]")
                skipped_count += 1

            progress.advance(task)

    # Summary
    console.print()
    if dry_run:
        console.print(f"[bold yellow]DRY RUN: Would organize {moved_count} photos[/bold yellow]")
        console.print(f"[dim]Run without --dry-run to actually move files[/dim]")
    else:
        console.print(f"[bold green]✓ Organized {moved_count} photos into {organized_dir}[/bold green]")
        if skipped_count > 0:
            console.print(f"[yellow]⚠ Skipped {skipped_count} photos (errors)[/yellow]")

    console.print()
    db.close()
