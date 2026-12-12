"""Extract traceable DRAFT lexical candidates; never infer meanings from verses.

Python 3.12+, standard library only. Original USFM stays outside the repository.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import uuid
import xml.etree.ElementTree as ET

MARKER = re.compile(r"\\(\+?[A-Za-z][A-Za-z0-9-]*\*?)\s?")
BLOCK = {"id", "usfm", "ide", "h", "toc1", "toc2", "toc3", "mt", "mt1",
         "mt2", "is", "ip", "iot", "io", "io1", "io2", "io3", "im", "s",
         "s1", "s2", "s3", "ms", "ms1", "r", "d", "sp", "qa"}
PARAGRAPH = {"p", "m", "q", "q1", "q2", "q3", "q4", "b", "pi", "pi1", "nb"}
INLINE = {"qs", "qs*", "sc", "sc*", "nd", "nd*", "add", "add*", "wj", "wj*",
          "k", "k*", "it", "it*", "bd", "bd*"}
NAMESPACE = uuid.UUID("081b8c39-9706-43ac-8ff6-bd028e37eae1")


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def compact(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def words(text: str) -> list[str]:
    # Preserve internal apostrophes and hyphens; preserve diacritics. No stemming.
    text = unicodedata.normalize("NFC", text).replace("\u2019", "'").replace("\u02bb", "'")
    tokens, current = [], ""
    for char in text:
        if unicodedata.category(char).startswith(("L", "M")):
            current += char
        elif char in "'-" and current:
            current += char
        else:
            if current.rstrip("'-"):
                tokens.append(current.rstrip("'-").casefold())
            current = ""
    if current.rstrip("'-"):
        tokens.append(current.rstrip("'-").casefold())
    return tokens


def parse_book(text: str, filename: str) -> tuple[list[dict], list[dict]]:
    matches = list(MARKER.finditer(text))
    book, chapter, verse = "", "", ""
    chunks: list[str] = []
    records, findings = [], []
    note = None
    include = False

    def flush() -> None:
        if verse:
            body = compact("".join(chunks))
            if not body:
                findings.append({"file": filename, "issue": "empty-verse", "reference": f"{book} {chapter}:{verse}"})
            records.append({"reference": f"{book} {chapter}:{verse}", "book": book,
                            "chapter": chapter, "verse": verse, "text": body, "file": filename})
        chunks.clear()

    for index, match in enumerate(matches):
        marker = match.group(1)
        payload = text[match.end():matches[index + 1].start() if index + 1 < len(matches) else len(text)]
        if marker in {"f", "x"}:
            if note:
                raise ValueError(f"{filename}: nested note")
            note = marker
            continue
        if note:
            if marker == note + "*":
                note = None
                if include and verse:
                    chunks.append(" " + payload)
            continue
        if marker == "id":
            book = payload.split()[0]
        elif marker == "c":
            flush()
            chapter = payload.strip()
            verse = ""
            include = False
        elif marker == "v":
            flush()
            fields = payload.strip().split(maxsplit=1)
            if not book or not chapter or not fields or not re.fullmatch(r"\d+[a-z]?(?:-\d+[a-z]?)?", fields[0]):
                raise ValueError(f"{filename}: invalid verse context {payload!r}")
            verse = fields[0]
            chunks.append(fields[1] if len(fields) > 1 else "")
            include = True
        elif marker in BLOCK:
            include = False
        elif marker in PARAGRAPH:
            include = True
            if verse:
                chunks.append(" " + payload)
        elif marker in INLINE:
            if include and verse:
                chunks.append(payload)
        else:
            raise ValueError(f"{filename}: unsupported USFM marker {marker}; update parser after review")
    if note:
        raise ValueError(f"{filename}: unclosed {note} note")
    flush()
    if not book:
        raise ValueError(f"{filename}: missing book identifier")
    return records, findings


def glossary_entries(text: str, filename: str) -> list[dict]:
    result = []
    # Source glossary is a mixed-language list. Do not label every headword Zeme.
    for match in re.finditer(r"\\k\s+([^\\]+)\\k\*\s*(.*?)(?=\\k\s|\Z)", text, re.S):
        headword, definition = match.groups()
        definition = re.sub(r"\\[A-Za-z][A-Za-z0-9]*\*?\s?", " ", definition)
        result.append({"id": str(uuid.uuid5(NAMESPACE, "glossary:" + headword.strip())),
                       "headword": compact(headword), "source_explanation": compact(definition),
                       "source": filename, "headword_language": "unconfirmed",
                       "explanation_language": "nzm", "status": "needs-speaker-review"})
    return result


def lift(entries: list[dict], path: Path, draft: bool, verses: dict[str, str] | None = None) -> None:
    root = ET.Element("lift", {"version": "0.13", "producer": "zeme-dictionary"})
    for item in entries:
        entry = ET.SubElement(root, "entry", {"id": item["id"], "guid": item["id"]})
        lexeme = ET.SubElement(entry, "lexical-unit")
        ET.SubElement(ET.SubElement(lexeme, "form", {"lang": "nzm"}), "text").text = item["headword"]
        if draft:
            note = ET.SubElement(entry, "note", {"type": "general"})
            ET.SubElement(ET.SubElement(note, "form", {"lang": "en"}), "text").text = (
                "DRAFT corpus word form; meaning, lemma, word boundaries and part of speech unreviewed. "
                f"Count: {item['frequency']}. References: {', '.join(item['references'])}.")
        sense = None
        if not draft:
            sense = ET.SubElement(entry, "sense", {"id": str(uuid.uuid5(NAMESPACE, item["id"] + ":sense"))})
            definition = ET.SubElement(sense, "definition")
            for lang, meaning in item["definitions"].items():
                ET.SubElement(ET.SubElement(definition, "form", {"lang": lang}), "text").text = meaning
        if verses:
            for reference in item.get("references", []):
                if reference not in verses:
                    raise ValueError(f"Missing example verse: {reference}")
                if sense is None:
                    sense = ET.SubElement(entry, "sense", {"id": str(uuid.uuid5(NAMESPACE, item["id"] + ":sense"))})
                example = ET.SubElement(sense, "example", {"source": reference})
                ET.SubElement(ET.SubElement(example, "form", {"lang": "nzm"}), "text").text = verses[reference]
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def build(source: Path, out: Path) -> dict:
    files = sorted(p for p in source.iterdir() if p.suffix.lower() in {".sfm", ".usfm"})
    if not files:
        raise ValueError("No SFM/USFM files found")
    manifest, verses, glossary, findings = [], [], [], []
    markers = Counter()
    for path in files:
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig", errors="strict")
        manifest.append({"file": path.name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
        markers.update(MARKER.findall(text))
        for number, line in enumerate(text.splitlines(), 1):
            if any("CYRILLIC" in unicodedata.name(c, "") for c in line):
                findings.append({"file": path.name, "line": number, "issue": "unexpected-cyrillic", "text": line})
        if re.search(r"^\\id\s+GLO\b", text, re.M):
            glossary.extend(glossary_entries(text, path.name))
        else:
            records, issues = parse_book(text, path.name)
            verses.extend(records)
            findings.extend(issues)
            if "en_English" in text.splitlines()[0]:
                findings.append({"file": path.name, "issue": "English-template-header"})
    references = [v["reference"] for v in verses]
    duplicate_refs = [ref for ref, count in Counter(references).items() if count > 1]
    if duplicate_refs:
        raise ValueError(f"Duplicate verse references: {duplicate_refs}")
    counts, refs = Counter(), defaultdict(list)
    for verse in verses:
        tokens = words(verse["text"])
        counts.update(tokens)
        # Original spelling is available in the referenced, unchanged verse text.
        for word in dict.fromkeys(tokens):
            if len(refs[word]) < 3:
                refs[word].append(verse["reference"])
    candidates = [{"id": str(uuid.uuid5(NAMESPACE, "word:" + word)), "headword": word,
                   "frequency": count, "references": refs[word], "status": "unreviewed-word-form",
                   "definitions": {"en": "", "hi": ""}, "reviewer": ""}
                  for word, count in sorted(counts.items(), key=lambda x: (-x[1], x[0]))]
    out.mkdir(parents=True, exist_ok=True)
    for name, value in [("source-manifest", manifest), ("verses", verses), ("candidates", candidates),
                        ("glossary-draft", glossary), ("findings", findings)]:
        write_json(out / (name + ".json"), value)
    lift(candidates, out / "DRAFT-candidates.lift", draft=True,
         verses={v['reference']: v['text'] for v in verses})
    report = {"source_files": len(files), "bible_books": len({v['book'] for v in verses}),
              "verse_records": len(verses), "word_tokens": sum(counts.values()),
              "candidate_word_forms": len(candidates), "glossary_entries": len(glossary),
              "findings": len(findings), "markers": dict(sorted(markers.items())),
              "status": "DRAFT: no linguistic approval; see project.json for the separate publication-permission record"}
    write_json(out / "audit.json", report)
    return report


def export_reviewed(reviewed: Path, out: Path, verses: dict[str, str] | None = None) -> int:
    entries = json.loads(reviewed.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError("A nonempty list of reviewed entries is required")
    ids, heads = set(), set()
    for item in entries:
        for field in ("headword", "reviewer"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise ValueError(f"Missing {field} in reviewed entry")
        if item.get("status") != "approved":
            raise ValueError("Only speaker-approved entries may be exported")
        definitions = item.get("definitions")
        if not isinstance(definitions, dict) or not all(isinstance(definitions.get(lang), str) and definitions[lang].strip() for lang in ("en", "hi")):
            raise ValueError("Reviewed English and Hindi definitions are required")
        if set(definitions) - {"en", "nzm", "hi"}:
            raise ValueError("Definition language must be en, nzm or hi")
        item["id"] = str(uuid.UUID(item["id"]))
        key = unicodedata.normalize("NFC", item["headword"]).casefold()
        if key in heads or item["id"] in ids:
            raise ValueError("Duplicate headword or entry ID; combine senses before export")
        ids.add(item["id"])
        heads.add(key)
    out.mkdir(parents=True, exist_ok=True)
    lift(entries, out / "zeme-dictionary.lift", draft=False, verses=verses)
    write_json(out / "dictionary.json", entries)
    return len(entries)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    extract = sub.add_parser("extract")
    extract.add_argument("--source", type=Path, required=True)
    extract.add_argument("--out", type=Path, default=Path(".local/draft"))
    export = sub.add_parser("export-reviewed")
    export.add_argument("--input", type=Path, required=True)
    export.add_argument("--out", type=Path, default=Path(".local/release"))
    export.add_argument("--verses", type=Path, help="Optional extracted verses.json for LIFT examples")
    args = parser.parse_args()
    if args.command == "extract":
        print(json.dumps(build(args.source, args.out), indent=2))
    else:
        verses = None
        if args.verses:
            verses = {v['reference']: v['text'] for v in json.loads(args.verses.read_text(encoding='utf-8'))}
        print(f"Exported {export_reviewed(args.input, args.out, verses)} reviewed entries")


if __name__ == "__main__":
    main()
