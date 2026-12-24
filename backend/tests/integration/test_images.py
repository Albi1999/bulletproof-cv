from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from bulletproof import engine, images, templates
from bulletproof.api import create_app
from bulletproof.workspace import WorkspaceError


def picture(kind: str = "JPEG", mode: str = "RGB", size=(900, 1200), color="red", **extra) -> bytes:
    buffer = io.BytesIO()
    Image.new(mode, size, color).save(buffer, kind, **extra)
    return buffer.getvalue()


@pytest.fixture
def illustrated(ready):
    profile = ready.profile()
    profile.photo = images.add(ready, "Me.JPG", picture())
    profile.certifications[0].badge = images.add(ready, "b.png", picture("PNG", "RGBA", (90, 90)))
    ready.save_profile(profile)
    return ready


def codes(ws, cv) -> list[str]:
    return [i.code for i in engine.build(ws, cv)[1].issues]


def test_a_picture_is_shrunk_and_loses_its_metadata(ws):
    exif = Image.Exif()
    exif[0x010E] = "secret place"
    content = picture(exif=exif)
    assert b"secret place" in content
    name = images.add(ws, "../../My Photo.jpeg", content)
    saved = (ws.root / "images" / name).read_bytes()
    assert name == "my-photo.jpg" and b"secret place" not in saved
    assert max(Image.open(io.BytesIO(saved)).size) == images.SIDE
    assert images.add(ws, "my photo.jpg", content) == "my-photo-2.jpg"


@pytest.mark.parametrize("content", [b"", b"<svg/>", b"GIF89a", picture()[:200]])
def test_what_is_not_a_picture_is_refused(ws, content):
    with pytest.raises(WorkspaceError, match="cannot be read"):
        images.add(ws, "x.png", content)


def test_every_included_template_shows_photo_and_badge(illustrated):
    cv = illustrated.variant("general")
    cv.show_photo = True
    for template in templates.available(illustrated):
        cv.template = template.name
        assert codes(illustrated, cv) == []


def test_each_cv_decides_what_to_show(illustrated):
    cv = illustrated.variant("general")
    sizes = {}
    for photo, badges in ((False, False), (False, True), (True, True)):
        cv.show_photo, cv.show_badges = photo, badges
        sizes[photo, badges] = len(engine.build(illustrated, cv)[0])
    assert sizes[False, False] < sizes[False, True] < sizes[True, True]


def test_a_template_without_pictures_gives_a_warning(illustrated):
    code = templates.source(illustrated, "classic").replace("photo()", "[]")
    templates.add(illustrated, "plain", code)
    cv = illustrated.variant("general")
    cv.template, cv.show_photo = "plain", True
    assert codes(illustrated, cv) == ["picture"]


def test_pictures_over_the_api(ws):
    client = TestClient(create_app(ws), base_url="http://127.0.0.1")
    name = client.post("/api/images", files={"file": ("me.jpg", picture())}).json()["name"]
    assert client.get(f"/api/images/{name}").headers["content-type"] == "image/jpeg"
    assert client.get("/api/images/..%2Fprofile.yaml").status_code in (400, 404)
    assert client.post("/api/images", files={"file": ("me.jpg", b"no")}).status_code == 400
