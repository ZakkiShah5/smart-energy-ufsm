import pytest

HEADER = (
    '"Data","P. Ativa Fund+Harm",'
    '"P. Ativa Fund+Harm A","P. Ativa Fund+Harm B","P. Ativa Fund+Harm C"'
)


def row(ts: str, total: str = "3000", a: str = "1000", b: str = "1000", c: str = "1000") -> str:
    """One CSV line in ISSO format."""
    return f'"{ts}","{total}","{a}","{b}","{c}"'


@pytest.fixture
def write_csv(tmp_path):
    """Helper that writes a tiny fake ISSO export (with BOM, like the real ones)."""

    def _write(name: str, rows: list[str], header: str = HEADER):
        path = tmp_path / name
        path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8-sig")
        return path

    return _write
