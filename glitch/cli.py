"""CLI entry point for glitch."""

import os
import sys
from pathlib import Path


def _setup_cuda_libraries():
    """Preload CUDA libraries from pip-installed nvidia packages."""
    import ctypes

    # Find nvidia packages in the venv's site-packages
    for site_path in sys.path:
        nvidia_dir = Path(site_path) / "nvidia"
        if nvidia_dir.is_dir():
            # Order matters - load dependencies first
            lib_order = [
                "cuda_runtime/lib/libcudart.so.12",
                "cublas/lib/libcublasLt.so.12",
                "cublas/lib/libcublas.so.12",
                "cufft/lib/libcufft.so.11",
                "curand/lib/libcurand.so.10",
                "cusolver/lib/libcusolver.so.11",
                "cusparse/lib/libcusparse.so.12",
                "cudnn/lib/libcudnn.so.9",
            ]
            for lib_rel in lib_order:
                lib_path = nvidia_dir / lib_rel
                if lib_path.exists():
                    try:
                        ctypes.CDLL(str(lib_path), mode=ctypes.RTLD_GLOBAL)
                    except OSError:
                        pass  # Some libs may have additional deps, that's ok
            break


_setup_cuda_libraries()

import typer
from rich.console import Console

app = typer.Typer(
    name="glitch",
    help="Incremental photo management with AI captioning and face recognition",
    no_args_is_help=True,
)
console = Console()


@app.command()
def add(
    path: str = typer.Argument(..., help="Path to photos to add"),
    context: str | None = typer.Option(None, "--context", "-c", help="User-provided context/blurb"),
):
    """Add new photos with optional context and date-based organization."""
    from .commands.add import run

    import asyncio

    asyncio.run(run(path, context))


@app.command()
def search(query: str = typer.Argument(..., help="Search query")):
    """Search photos by caption, objects, people, etc."""
    from .commands.search import run

    run(query)


@app.command()
def organize(
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview changes without moving files"),
):
    """Organize existing photos by date (without captioning)."""
    from .commands.organize import run

    run(dry_run)


@app.command()
def status():
    """Show database statistics."""
    from .commands.status import run

    run()


@app.command()
def recaption(path: str | None = typer.Argument(None, help="Path to photos to re-caption")):
    """Re-caption existing photos (if model improves)."""
    from .commands.recaption import run

    import asyncio

    asyncio.run(run(path))


def main():
    """Main entry point."""
    app()


if __name__ == "__main__":
    main()
