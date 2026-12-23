"""Make a distributable source and aggregate-research ZIP with a strict allowlist."""

import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = [
    "src",
    "apps",
    "cpp",
    "tests",
    "scripts",
    "reports/reference",
    "reports/baselines",
    "reports/v2",
    "results",
    "data/sample",
    "docs",
    "migrations",
    "benchmarks",
    "configs",
    "notebooks",
    ".streamlit",
    ".github",
]
EXT = {
    ".py",
    ".cpp",
    ".hpp",
    ".ps1",
    ".sh",
    ".toml",
    ".ini",
    ".txt",
    ".md",
    ".ipynb",
    ".json",
    ".csv",
    ".html",
    ".jpg",
    ".pdf",
    ".png",
    ".yml",
    ".gitkeep",
}


def package():
    paths = [
        ROOT / f
        for f in [
            "LICENSE",
            "pyproject.toml",
            "requirements.txt",
            "requirements-windows.txt",
            "docker-compose.yml",
            "Dockerfile",
            ".dockerignore",
            ".gitignore",
            ".env.example",
            ".clang-format",
            ".gitattributes",
            ".pre-commit-config.yaml",
            "alembic.ini",
            "data/manifest.json",
            "data/README.md",
            "build/deps/.gitkeep",
            "data/raw/.gitkeep",
            "data/synthetic/.gitkeep",
            "data/processed/.gitkeep",
            "artifacts/.gitkeep",
        ]
    ]
    paths += list(ROOT.glob("*.md"))
    for d in DIRECTORIES:
        paths.extend(
            p
            for p in (ROOT / d).rglob("*")
            if p.is_file()
            and p.suffix in EXT
            and "resume" not in p.name.lower()
            and not any(k.endswith(".egg-info") or k == "__pycache__" for k in p.parts)
        )
    target = ROOT / "QuantRisk-public.zip"
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as z:
        for p in sorted(set(paths)):
            info = ZipInfo(
                "quant-risk-engine/" + p.relative_to(ROOT).as_posix(), (2026, 1, 1, 0, 0, 0)
            )
            info.compress_type = ZIP_DEFLATED
            info.external_attr = (0o100755 if p.suffix == ".sh" else 0o100644) << 16
            z.writestr(info, p.read_bytes())
    with ZipFile(target) as z:
        assert z.testzip() is None
        print(
            len(z.namelist()),
            target.stat().st_size,
            hashlib.sha256(target.read_bytes()).hexdigest(),
        )


if __name__ == "__main__":
    package()
