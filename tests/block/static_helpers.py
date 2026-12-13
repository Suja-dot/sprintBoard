"""B10 정적 파일 시험이 함께 쓰는 읽기 도우미 (6차부터 새 시험 파일은 이것을 쓴다)."""

from pathlib import Path

STATIC = Path(__file__).resolve().parents[2] / "src" / "static"
JS_DIR = STATIC / "js"
CSS_DIR = STATIC / "css"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def table(text: str, start: str) -> str:
    """JS 의 `export const X = {` 부터 줄 첫머리 `};` 앞까지."""
    block = text[text.index(start) :]
    return block[: block.index("\n};")]


def rule(css: str, selector: str) -> str:
    """CSS 에서 `selector {` 부터 첫 `}` 앞까지."""
    block = css[css.index(f"{selector} {{") :]
    return block[: block.index("}")]
