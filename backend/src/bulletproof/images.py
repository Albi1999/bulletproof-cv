"""The person's photo and certification badges. They go in the PDF and nowhere else."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from bulletproof.workspace import Workspace, WorkspaceError, slugify

FORMATS = ("PNG", "JPEG", "WEBP")
MAX_PIXELS = 50_000_000
SIDE = 500  # enough for print at the size a CV shows


def add(ws: Workspace, filename: str, content: bytes) -> str:
    """Save a small copy without metadata, such as the place a photo was taken."""
    try:
        with Image.open(io.BytesIO(content), formats=FORMATS) as original:
            if original.width * original.height > MAX_PIXELS:
                raise WorkspaceError("The picture is too large")
            picture = ImageOps.exif_transpose(original)
            picture.thumbnail((SIDE, SIDE))
            clear = picture.has_transparency_data
            # A new image: pixels only, whatever else the file carried.
            copy = Image.new("RGBA" if clear else "RGB", picture.size)
            copy.paste(picture.convert(copy.mode))
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise WorkspaceError("The picture cannot be read. Use PNG, JPEG or WebP") from exc
    folder = ws.root / "images"
    folder.mkdir(exist_ok=True)
    stem, suffix = slugify(Path(filename).stem), ".png" if clear else ".jpg"
    name, n = stem + suffix, 2
    while (folder / name).exists():
        name, n = f"{stem}-{n}{suffix}", n + 1
    copy.save(folder / name, quality=88)
    return name


def find(ws: Workspace, name: str) -> Path:
    # Compare names instead of building a path from input.
    for path in (ws.root / "images").glob("*"):
        if path.name == name:
            return path
    raise WorkspaceError(f"There is no picture named {name}")


def used(ws: Workspace) -> dict[str, bytes]:
    """The pictures the profile refers to."""
    profile = ws.profile()
    names = {profile.photo, *(c.badge for c in profile.certifications)} - {""}
    return {name: find(ws, name).read_bytes() for name in names}
