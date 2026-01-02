"""Show detected faces for a photo."""

from pathlib import Path

from rich.console import Console
from rich.table import Table

from ..db import Database
from ..faces import FaceRecognizer

console = Console()


def run(
    path: str,
    photo_id: int | None = None,
    debug: bool = False,
    recheck: bool = False,
    explain: bool = False,
) -> None:
    """Show faces for a specific photo."""
    console.print(f"\n[bold cyan]Faces for photo[/bold cyan]: {path}\n")

    db = Database()
    db.initialize()

    matches = []
    if photo_id is not None:
        matches = [{"id": photo_id, "file_path": None, "original_path": None}]
    else:
        matches = db.find_photos_by_path(Path(path))

    if len(matches) == 0:
        console.print("[yellow]No matching photo found in the database.[/yellow]\n")
        db.close()
        return

    if len(matches) > 1 and photo_id is None:
        console.print("[yellow]Multiple photos matched. Use --photo-id to disambiguate:[/yellow]\n")
        for match in matches:
            file_path = match["file_path"] or ""
            original_path = match["original_path"] or ""
            console.print(f"[dim]{match['id']}[/dim] {file_path} {original_path}".rstrip())
        console.print()
        db.close()
        return

    photo_row = matches[0]
    photo_id = photo_row["id"]

    face_records = db.get_face_records_for_photo(photo_id)
    if len(face_records) == 0:
        console.print("[yellow]No faces detected for this photo.[/yellow]\n")
        db.close()
        return

    recognizer = None
    if debug or recheck or explain:
        recognizer = FaceRecognizer()
        recognizer.load_known_embeddings_from_db(db)
        if len(recognizer.known_people) == 0:
            console.print("[yellow]No known embeddings loaded; matching will be limited.[/yellow]\n")
        if debug or explain:
            console.print(f"[dim]Match threshold: {recognizer.match_threshold:.2f}[/dim]\n")

    if recheck and recognizer is not None:
        updated_faces = 0
        matched_faces = 0
        for record in face_records:
            if record["embedding"] is None or record["from_digikam"]:
                continue
            match_id, match_score = recognizer.match_face(record["embedding"])
            if match_id is not None:
                matched_faces += 1
            if match_id != record["person_id"] or record["confidence"] != match_score:
                db.update_face_match(record["id"], match_id, match_score)
                updated_faces += 1
        console.print(
            f"[dim]Rechecked {len(face_records)} faces: "
            f"{matched_faces} matched, {updated_faces} updated.[/dim]\n"
        )
        face_records = db.get_face_records_for_photo(photo_id)

    faces = db.get_faces_for_photo(photo_id)

    table = Table(show_header=True, header_style="bold")
    table.add_column("Person", style="cyan")
    table.add_column("Confidence", style="green", justify="right")
    table.add_column("BBox (x,y,w,h)", style="white")
    table.add_column("Source", style="magenta")
    table.add_column("Cluster", style="dim", justify="right")
    if debug or explain:
        table.add_column("Best Match", style="yellow")
        table.add_column("Best Score", style="yellow", justify="right")

    record_by_id = {record["id"]: record for record in face_records}

    for face in faces:
        record = record_by_id.get(face["id"])
        person = face["person_name"] or "Unknown"
        confidence = f"{face['confidence']:.2f}" if face["confidence"] is not None else ""
        bbox = ",".join(str(v) for v in face["bbox"])
        source = "digikam" if face["from_digikam"] else "auto"
        cluster = "" if face["cluster_id"] is None else str(face["cluster_id"])
        if (debug or explain) and recognizer is not None and record and record["embedding"] is not None:
            best_id, best_score = recognizer.best_match(record["embedding"])
            best_name = recognizer.person_names.get(str(best_id), "") if best_id else ""
            best_score_str = f"{best_score:.2f}" if best_score is not None else ""
            table.add_row(person, confidence, bbox, source, cluster, best_name, best_score_str)
        else:
            table.add_row(person, confidence, bbox, source, cluster)

    console.print(table)
    console.print()
    db.close()
