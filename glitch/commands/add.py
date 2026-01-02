"""Add new photos with AI captioning and face recognition."""

import asyncio
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from ..caption import CaptionClient
from ..config import get_settings
from ..db import Database
from ..exif import extract_exif
from ..faces import FaceRecognizer
from ..models import Photo
from ..organize import organize_photo

console = Console()


async def run(path: str, context: str | None = None):
    """Add new photos with optional context and file organization."""
    photo_path = Path(path)

    if not photo_path.exists():
        console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
        return

    # Find all photos
    photos = []
    if photo_path.is_file():
        if photo_path.suffix.lower() in [".jpg", ".jpeg", ".png"]:
            photos = [photo_path]
    else:
        photos = list(photo_path.rglob("*.jpg")) + list(photo_path.rglob("*.jpeg"))
        photos += list(photo_path.rglob("*.JPG")) + list(photo_path.rglob("*.JPEG"))

    if len(photos) == 0:
        console.print(f"[yellow]No photos found in {path}[/yellow]")
        return

    console.print(f"\n[bold cyan]Adding {len(photos)} photos...[/bold cyan]\n")

    # Initialize components
    db = Database()
    db.initialize()

    face_recognizer = FaceRecognizer()
    face_recognizer.load_known_embeddings_from_db(db)

    caption_client = CaptionClient()
    settings = get_settings()

    # Process with configurable concurrency
    semaphore = asyncio.Semaphore(settings.processing.concurrency)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task(f"Processing photos...", total=len(photos))

        async def process_photo(photo_path: Path):
            async with semaphore:
                start_time = datetime.now()

                try:
                    # 1. Extract EXIF metadata
                    exif_data = extract_exif(photo_path)

                    # 2. Organize by date
                    new_path = organize_photo(photo_path, exif_data["date_taken"])

                    # 3. Insert photo into database
                    stat = new_path.stat()
                    photo = Photo(
                        file_path=str(new_path),
                        original_path=str(photo_path) if new_path != photo_path else None,
                        file_size=stat.st_size,
                        date_taken=exif_data["date_taken"],
                        date_modified=datetime.fromtimestamp(stat.st_mtime),
                        user_context=context,
                        model_version=caption_client.model,
                    )
                    photo_id = db.insert_photo(photo)

                    # 4. Generate caption with vLLM
                    caption = await caption_client.caption(new_path, photo_id, context)
                    db.insert_caption(caption)

                    # 5. Detect faces with InsightFace
                    faces = face_recognizer.detect_faces(new_path)

                    # Convert person_id (currently string from match_face) to int
                    for face in faces:
                        if face.person_id is not None:
                            # person_id from match_face is actually a string, convert to int
                            face.person_id = int(face.person_id)
                        face.photo_id = photo_id
                        db.insert_face(face)

                    # Update processing duration
                    duration = (datetime.now() - start_time).total_seconds()

                    progress.advance(task)

                except Exception as e:
                    console.print(f"[red]Error processing {photo_path}: {e}[/red]")
                    progress.advance(task)

        await asyncio.gather(*[process_photo(p) for p in photos])

    console.print(f"\n[bold green]✓ Successfully added {len(photos)} photos[/bold green]\n")

    # Show stats
    stats = db.get_stats()
    console.print(f"[dim]Total photos in database: {stats['total_photos']}[/dim]")
    console.print(f"[dim]Total faces detected: {stats['total_faces']}[/dim]")

    db.close()

    console.print(
        "\n[dim]You can now run 'glitch search' to find photos.[/dim]\n"
    )
