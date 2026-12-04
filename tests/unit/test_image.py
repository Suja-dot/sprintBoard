"""캐릭터 얼굴 이미지 처리 단위 시험."""

import io

import pytest
from PIL import Image

from src.characters import (
    AVATAR_SIZE,
    MAX_UPLOAD_BYTES,
    check_accessory,
    check_colors,
    process_image,
)
from src.errors import ValidationError
from tests.conftest import image_bytes


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP"])
def test_allowed_formats_become_square_png(fmt):
    output = process_image(image_bytes(fmt, (120, 60)))
    with Image.open(io.BytesIO(output)) as image:
        assert image.format == "PNG"
        assert image.size == (AVATAR_SIZE, AVATAR_SIZE)


def test_gif_rejected():
    with pytest.raises(ValidationError, match="PNG"):
        process_image(image_bytes("GIF"))


def test_text_file_rejected():
    with pytest.raises(ValidationError, match="읽을 수 없"):
        process_image(b"hello, not an image")


def test_empty_and_too_big_rejected():
    with pytest.raises(ValidationError):
        process_image(b"")
    with pytest.raises(ValidationError, match="2MB"):
        process_image(b"0" * (MAX_UPLOAD_BYTES + 1))


def test_too_many_pixels_rejected(monkeypatch):
    monkeypatch.setattr("src.characters.MAX_PIXELS", 100)
    with pytest.raises(ValidationError, match="너무 커요"):
        process_image(image_bytes("PNG", (20, 20)))


def test_metadata_removed():
    source = io.BytesIO()
    image = Image.new("RGB", (50, 50))
    exif = image.getexif()
    exif[0x010F] = "SecretCamera"
    image.save(source, format="JPEG", exif=exif)
    output = process_image(source.getvalue())
    assert b"SecretCamera" not in output


def test_color_and_accessory_validation():
    colors = {"skin": "#FFFFFF", "hair": "#000000", "outfit": "#123abc"}
    assert check_colors(colors)["skin"] == "#ffffff"
    with pytest.raises(ValidationError):
        check_colors({"skin": "red", "hair": "#000000", "outfit": "#000000"})
    with pytest.raises(ValidationError):
        check_colors({"skin": "#ffffff"})
    assert check_accessory(None) == "none"
    with pytest.raises(ValidationError):
        check_accessory("cape")
