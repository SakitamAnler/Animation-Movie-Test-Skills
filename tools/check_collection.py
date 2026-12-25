"""Check the catalog, relative documentation links, and Codex picker metadata offline."""
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ERRORS = []


def read(path):
    return path.read_text(encoding="utf-8-sig")


def fail(path, message):
    ERRORS.append(f"{path.relative_to(ROOT)}: {message}")


def field(path, text, key):
    match = re.search(rf"(?m)^[ \t]*{re.escape(key)}:[ \t]*(.+)$", text)
    if not match:
        fail(path, f"Missing {key}")
        return ""
    return match[1].strip().strip("\"'")


def module_check(path, catalog):
    name = path.name
    skill = path / "SKILL.md"
    ui = path / "agents/openai.yaml"
    for file in (skill, ui, path / "README.md"):
        if not file.is_file():
            fail(file, "Missing module file")
            return
    content = read(skill).split("---", 2)
    if len(content) != 3 or content[0].strip() or field(skill, content[1], "name") != name:
        fail(skill, "Directory name and skill name must match")
    meta = read(ui)
    if field(ui, meta, "display_name") != name:
        fail(ui, "Keep the title identical to the invocation name")
    short = field(ui, meta, "short_description")
    if not 25 <= len(short) <= 64 or not re.search(r"[\u4e00-\u9fff]", short):
        fail(ui, "Supply a concise Chinese description (25–64 characters)")
    if set(re.findall(r"\$([a-z0-9-]+)", field(ui, meta, "default_prompt"))) != {name}:
        fail(ui, "Example must call only this module")
    if f"skills/{name}/" not in catalog or "$" + name not in catalog:
        fail(path, "Module missing from README")
    for other in path.rglob("SKILL.md"):
        if other != skill:
            fail(other, "Nested skill inside module")


def links(path):
    # The collection uses inline links, simple heading anchors and fenced examples.
    body = re.sub(r"(?ms)^([~\x60]{3,})[^\n]*\n.*?^\1\s*$", "", read(path))
    body = re.sub(r"\x60[^\x60\n]+\x60", "", body)
    for match in re.finditer(r'\]\(([^)\s]+)\)|(?:src|href)="([^"]+)"', body):
        value = match.group(1) or match.group(2)
        ref = urlsplit(value)
        if ref.scheme or ref.netloc:
            continue
        target = (path.parent / unquote(ref.path)).resolve() if ref.path else path
        if not target.is_relative_to(ROOT) or not target.exists():
            fail(path, f"Invalid relative path {value}")
            continue
        if ref.fragment and target.suffix == ".md":
            anchor = unquote(ref.fragment).lower()
            headings = re.findall(r"(?m)^#{1,6}\s+(.+)$", read(target))
            slugs = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
            if anchor not in slugs:
                fail(path, f"Missing heading {value}")
        yield value


def main():
    catalog = read(ROOT / "README.md")
    modules = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir() and not p.name.startswith("."))
    if not modules:
        raise SystemExit("No modules")
    for module in modules:
        module_check(module, catalog)
    docs = [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md"), *(ROOT / "skills").rglob("*.md")]
    count = sum(1 for path in docs for _ in links(path))
    if ERRORS:
        sys.exit("\n".join(ERRORS))
    print(f"OK: {len(modules)} modules, {len(docs)} Markdown files, {count} local links")


if __name__ == "__main__":
    main()
