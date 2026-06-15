#!/usr/bin/env python3
"""Analyze source material for knowledge-card pagination suggestions."""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys
from dataclasses import dataclass


HEADING_RE = re.compile(r"^\s*(#{1,6})\s*(.+?)\s*$")
BULLET_RE = re.compile(
    r"^\s*(?:[-*+•●◦▪▫]|(?:\d+|[A-Za-z]|[一二三四五六七八九十]+)[\.\)、])\s+(.+?)\s*$"
)
CN_CHAR_RE = re.compile(r"[\u3400-\u9fff]")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?；;])\s+")
WHITESPACE_RE = re.compile(r"\s+")


@dataclass
class Unit:
    label: str
    text: str
    char_count: int
    point_count: int


def load_text(args: argparse.Namespace) -> str:
    if args.text is not None:
        return args.text

    if args.path:
        return pathlib.Path(args.path).read_text(encoding="utf-8")

    if args.stdin or not sys.stdin.isatty():
        return sys.stdin.read()

    raise SystemExit("Provide a file path, --text, or --stdin input.")


def normalize_text(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def visible_char_count(text: str) -> int:
    return len(WHITESPACE_RE.sub("", text))


def english_word_count(text: str) -> int:
    return len(WORD_RE.findall(text))


def chinese_char_count(text: str) -> int:
    return len(CN_CHAR_RE.findall(text))


def clean_heading_text(line: str) -> str:
    heading_match = HEADING_RE.match(line)
    if heading_match:
        return heading_match.group(2).strip()
    return line.strip().lstrip("#").strip()


def extract_title(lines: list[str]) -> str:
    for line in lines:
        stripped = clean_heading_text(line)
        if stripped:
            return stripped
    return "Untitled"


def remove_title_once(lines: list[str], title: str) -> list[str]:
    removed = False
    filtered: list[str] = []
    for line in lines:
        stripped = clean_heading_text(line)
        if not removed and stripped == title:
            removed = True
            continue
        filtered.append(line)
    return filtered


def split_blocks(lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in lines:
        if line.strip():
            current.append(line.rstrip())
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def bullet_points(lines: list[str]) -> tuple[list[str], int]:
    points: list[str] = []
    max_depth = 1
    for line in lines:
        match = BULLET_RE.match(line)
        if not match:
            continue
        indent = len(line) - len(line.lstrip(" \t"))
        depth = indent // 2 + 1
        max_depth = max(max_depth, depth)
        points.append(match.group(1).strip())
    return points, max_depth


def heading_sections(lines: list[str]) -> tuple[list[tuple[str, list[str]]], int]:
    sections: list[tuple[str, list[str]]] = []
    current_title = ""
    current_body: list[str] = []
    max_heading_level = 1

    for line in lines:
        match = HEADING_RE.match(line)
        if match:
            if current_title or current_body:
                sections.append((current_title or "Section", current_body))
            current_title = match.group(2).strip()
            current_body = []
            max_heading_level = max(max_heading_level, len(match.group(1)))
            continue

        if line.strip():
            current_body.append(line.strip())

    if current_title or current_body:
        sections.append((current_title or "Section", current_body))

    sections = [(title, body) for title, body in sections if title or body]
    return sections, max_heading_level


def sentence_chunks(text: str) -> list[str]:
    if not text.strip():
        return []

    parts = [part.strip() for part in SENTENCE_SPLIT_RE.split(text) if part.strip()]
    if len(parts) <= 1 and len(text) > 120:
        midpoint = len(text) // 2
        split_at = text.find("，", midpoint)
        if split_at == -1:
            split_at = midpoint
        parts = [text[:split_at].strip(), text[split_at:].strip()]
        parts = [part for part in parts if part]
    return parts or [text.strip()]


def truncate_label(text: str, limit: int = 22) -> str:
    compact = " ".join(text.split())
    return compact if len(compact) <= limit else compact[: limit - 1] + "..."


def build_units(lines: list[str], title: str) -> tuple[list[Unit], int, int, int]:
    body_lines = remove_title_once(lines, title)
    joined_body = "\n".join(body_lines).strip()
    blocks = split_blocks(body_lines)
    points, bullet_depth = bullet_points(body_lines)
    sections, heading_depth = heading_sections(body_lines)
    paragraph_blocks = [
        " ".join(line.strip() for line in block if line.strip()) for block in blocks
    ]
    paragraph_blocks = [block for block in paragraph_blocks if block]

    units: list[Unit] = []

    if len(sections) > 1:
        for title_text, body in sections:
            body_text = " ".join(body).strip()
            if not body_text:
                continue
            section_points, _ = bullet_points(body)
            units.append(
                Unit(
                    label=title_text,
                    text=body_text,
                    char_count=visible_char_count(body_text),
                    point_count=max(1, len(section_points) or len(sentence_chunks(body_text))),
                )
            )
    elif len(points) >= 4:
        for index, point in enumerate(points, start=1):
            units.append(
                Unit(
                    label=f"Point {index}",
                    text=point,
                    char_count=visible_char_count(point),
                    point_count=1,
                )
            )
    else:
        for block in paragraph_blocks:
            chunks = sentence_chunks(block) if len(block) > 120 else [block]
            for index, chunk in enumerate(chunks, start=1):
                label = truncate_label(chunk)
                if len(chunks) > 1:
                    label = f"{label} ({index})"
                units.append(
                    Unit(
                        label=label,
                        text=chunk,
                        char_count=visible_char_count(chunk),
                        point_count=1,
                    )
                )

    if not units and joined_body:
        units.append(
            Unit(
                label=truncate_label(joined_body),
                text=joined_body,
                char_count=visible_char_count(joined_body),
                point_count=max(1, len(sentence_chunks(joined_body))),
            )
        )

    point_count = len(points) if points else max(1, len(paragraph_blocks) or len(units))
    structure_depth = max(heading_depth, bullet_depth)
    heading_count = sum(1 for line in body_lines if HEADING_RE.match(line))
    return units, point_count, structure_depth, heading_count


def estimate_pages(
    char_count: int, point_count: int, structure_depth: int, max_chars: int, max_points: int
) -> tuple[int, list[str]]:
    char_pages = max(1, math.ceil(max(char_count, 1) / max_chars))
    point_pages = max(1, math.ceil(max(point_count, 1) / max_points))

    if char_count <= 300 and point_count <= 8 and structure_depth <= 3:
        rule_pages = 1
    elif char_count <= 600 and point_count <= 16:
        rule_pages = 2
    elif char_count <= 900 and point_count <= 24:
        rule_pages = 3
    else:
        rule_pages = max(char_pages, point_pages)

    if structure_depth > 3 and rule_pages == 1:
        rule_pages = 2

    pages = max(rule_pages, char_pages, point_pages)
    reasons = [
        f"visible characters: {char_count}",
        f"content points: {point_count}",
        f"structure depth: {structure_depth}",
        f"character-based pages: {char_pages}",
        f"point-based pages: {point_pages}",
    ]
    return pages, reasons


def split_unit(unit: Unit) -> list[Unit]:
    chunks = sentence_chunks(unit.text)
    if len(chunks) > 1:
        midpoint = max(1, len(chunks) // 2)
        left = " ".join(chunks[:midpoint]).strip()
        right = " ".join(chunks[midpoint:]).strip()
        if left and right:
            return [
                Unit(
                    label=f"{unit.label} A",
                    text=left,
                    char_count=visible_char_count(left),
                    point_count=max(1, math.ceil(unit.point_count / 2)),
                ),
                Unit(
                    label=f"{unit.label} B",
                    text=right,
                    char_count=visible_char_count(right),
                    point_count=max(1, unit.point_count - math.ceil(unit.point_count / 2)),
                ),
            ]

    midpoint = max(1, len(unit.text) // 2)
    split_at = unit.text.find("，", midpoint)
    if split_at == -1:
        split_at = midpoint
    left = unit.text[:split_at].strip()
    right = unit.text[split_at:].strip()
    if left and right:
        return [
            Unit(
                label=f"{unit.label} A",
                text=left,
                char_count=visible_char_count(left),
                point_count=max(1, math.ceil(unit.point_count / 2)),
            ),
            Unit(
                label=f"{unit.label} B",
                text=right,
                char_count=visible_char_count(right),
                point_count=max(1, unit.point_count - math.ceil(unit.point_count / 2)),
            ),
        ]
    return [unit]


def expand_units(units: list[Unit], page_count: int) -> list[Unit]:
    expanded = list(units)
    while expanded and len(expanded) < page_count:
        index = max(range(len(expanded)), key=lambda idx: expanded[idx].char_count)
        candidate = expanded[index]
        split = split_unit(candidate)
        if len(split) == 1:
            break
        expanded[index : index + 1] = split
    return expanded


def group_units(units: list[Unit], page_count: int) -> list[list[Unit]]:
    if not units:
        return []

    units = expand_units(units, page_count)
    page_count = max(1, min(page_count, len(units)))
    target_chars = max(1, math.ceil(sum(unit.char_count for unit in units) / page_count))
    target_points = max(1, math.ceil(sum(unit.point_count for unit in units) / page_count))

    groups: list[list[Unit]] = []
    current: list[Unit] = []
    current_chars = 0
    current_points = 0

    for index, unit in enumerate(units):
        remaining_units = len(units) - index
        remaining_pages = max(1, page_count - len(groups))
        should_break = (
            current
            and (current_chars + unit.char_count > target_chars or current_points + unit.point_count > target_points)
            and remaining_units >= remaining_pages
        )

        if should_break:
            groups.append(current)
            current = []
            current_chars = 0
            current_points = 0

        current.append(unit)
        current_chars += unit.char_count
        current_points += unit.point_count

    if current:
        groups.append(current)

    while len(groups) > page_count:
        last = groups.pop()
        groups[-1].extend(last)

    while len(groups) < page_count and any(len(group) > 1 for group in groups):
        index = max(range(len(groups)), key=lambda idx: len(groups[idx]))
        group = groups[index]
        midpoint = len(group) // 2
        groups[index : index + 1] = [group[:midpoint], group[midpoint:]]

    return groups


def page_theme(group: list[Unit], page_number: int, total_pages: int) -> str:
    labels = [unit.label for unit in group[:3] if unit.label]
    theme = " / ".join(labels) if labels else f"Page {page_number}"
    if page_number == 1 and total_pages > 1:
        return f"Intro + {theme}"
    if page_number == total_pages and total_pages > 1:
        return f"{theme} + closing"
    return theme


def as_markdown(payload: dict[str, object]) -> str:
    counts = payload["counts"]
    pages = payload["pages"]
    lines = [
        f"Title: {payload['title']}",
        "",
        "Counts:",
        f"- visible characters: {counts['visible_characters']}",
        f"- Chinese characters: {counts['chinese_characters']}",
        f"- English words/numbers: {counts['english_words_and_numbers']}",
        f"- content points: {counts['content_points']}",
        f"- heading count: {counts['heading_count']}",
        f"- estimated structure depth: {counts['structure_depth']}",
        "",
        "Recommendation:",
        f"- recommended pages: {payload['recommended_pages']}",
    ]

    for reason in payload["reasons"]:
        lines.append(f"- {reason}")

    lines.extend(["", "Suggested pagination:"])
    for page in pages:
        lines.append(
            f"{page['page']}. {page['theme']} "
            f"(chars: {page['visible_characters']}, points: {page['content_points']})"
        )
        for item in page["items"]:
            lines.append(f"   - {item}")

    return "\n".join(lines)


def build_payload(args: argparse.Namespace) -> dict[str, object]:
    text = normalize_text(load_text(args))
    lines = text.split("\n")
    title = extract_title(lines)
    units, point_count, structure_depth, heading_count = build_units(lines, title)
    visible_chars = visible_char_count(text)
    chinese_chars = chinese_char_count(text)
    english_words = english_word_count(text)
    recommended_pages, reasons = estimate_pages(
        visible_chars,
        point_count,
        structure_depth,
        args.max_chars_per_page,
        args.max_points_per_page,
    )
    page_groups = group_units(units, recommended_pages)

    pages = []
    for page_number, group in enumerate(page_groups, start=1):
        pages.append(
            {
                "page": page_number,
                "theme": page_theme(group, page_number, len(page_groups)),
                "visible_characters": sum(unit.char_count for unit in group),
                "content_points": sum(unit.point_count for unit in group),
                "items": [truncate_label(unit.text, 40) for unit in group[:5]],
            }
        )

    return {
        "title": title,
        "counts": {
            "visible_characters": visible_chars,
            "chinese_characters": chinese_chars,
            "english_words_and_numbers": english_words,
            "content_points": point_count,
            "heading_count": heading_count,
            "structure_depth": structure_depth,
        },
        "recommended_pages": len(page_groups) or recommended_pages,
        "reasons": reasons,
        "pages": pages,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze text and suggest pagination for knowledge-card prompts."
    )
    parser.add_argument("path", nargs="?", help="Optional path to a text or markdown file.")
    parser.add_argument("--stdin", action="store_true", help="Read content from standard input.")
    parser.add_argument("--text", help="Analyze inline text.")
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format.",
    )
    parser.add_argument(
        "--max-chars-per-page",
        type=int,
        default=300,
        help="Soft maximum visible characters per page.",
    )
    parser.add_argument(
        "--max-points-per-page",
        type=int,
        default=8,
        help="Soft maximum content points per page.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    payload = build_payload(args)
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(as_markdown(payload))


if __name__ == "__main__":
    main()
