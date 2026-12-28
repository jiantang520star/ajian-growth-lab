#!/usr/bin/env python3
"""Render approved article data into the fixed rich-text template (no publishing)."""
from __future__ import annotations
import argparse
from datetime import date
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
PAR = 'font-size:16px;line-height:1.85;color:#514B43;letter-spacing:0.5px;margin:0 0 18px;'
EM = 'color:#8D6549;font-weight:700;'
QUOTE = 'background-color:#F5F0E6;border-left:3px solid #B58D70;padding:16px;margin:20px 0;color:#8D6549;font-weight:600;line-height:1.85;'
LINE = '<section style="border-top:1px solid #E8DED2;margin:30px 0;"></section>'
SUBTITLE_FIELD = '<p style="font-size:20px;color:#8D6549;line-height:1.5;margin:0 0 14px;">{{SUBTITLE}}</p>'
TOKEN = re.compile(r"\{\{([A-Z_]+)\}\}")


def cleaned(value, field, *, allow_empty=False):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    value = value.strip()
    if not allow_empty and not value:
        raise ValueError(f"{field} cannot be empty")
    if TOKEN.search(value):
        raise ValueError(f"{field} contains an unresolved template field")
    return escape(value).replace("\n", "<br>")


def paragraph(block):
    if "text" in block and "parts" in block:
        raise ValueError("paragraph takes text OR parts, not both")
    if "parts" not in block:
        return cleaned(block.get("text"), "paragraph.text")
    parts = block["parts"]
    if not isinstance(parts, list) or not parts:
        raise ValueError("paragraph.parts must be a nonempty list")
    output = []
    for part in parts:
        if isinstance(part, str):
            output.append(cleaned(part, "paragraph.parts", allow_empty=True))
        elif isinstance(part, dict) and set(part) <= {"text", "emphasis"}:
            if "emphasis" in part and not isinstance(part["emphasis"], bool):
                raise ValueError("emphasis must be a boolean")
            text = cleaned(part.get("text"), "part.text")
            output.append(f'<strong style="{EM}">{text}</strong>' if part.get("emphasis") else text)
        else:
            raise ValueError("invalid paragraph part")
    if not any(output):
        raise ValueError("paragraph cannot be empty")
    return "".join(output)


def render(data):
    if not isinstance(data, dict):
        raise ValueError("article must be a JSON object")
    vol = data.get("vol")
    if not isinstance(vol, str) or not re.fullmatch(r"\d{1,5}", vol, re.ASCII):
        raise ValueError("vol must be confirmed digits in a string, with leading zeros if needed")
    title = cleaned(data.get("title"), "title")
    subtitle = cleaned(data.get("subtitle", ""), "subtitle", allow_empty=True)
    category = cleaned(data.get("category"), "category")
    raw_date = data.get("date")
    if not isinstance(raw_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw_date):
        raise ValueError("date must be YYYY-MM-DD")
    stamp = date.fromisoformat(raw_date).strftime("%Y.%m.%d")
    blocks = data.get("blocks")
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("blocks must be a nonempty list")
    rendered = []
    heading = 0
    has_text = False
    for block in blocks:
        if not isinstance(block, dict):
            raise ValueError("each block must be an object")
        kind = block.get("type")
        if kind == "heading":
            heading += 1
            text = cleaned(block.get("text"), "heading.text")
            rendered.append(LINE + f'<section style="margin:26px 0 20px;"><p style="font-size:20px;font-weight:700;color:#39352E;line-height:1.6;"><span style="display:inline-block;background-color:#F5F0E6;color:#8D6549;padding:5px 10px;margin-right:10px;font-size:24px;">{heading:02d}</span>{text}</p><p style="width:36px;border-bottom:2px solid #B58D70;margin:8px 0 0;">&nbsp;</p></section>')
        elif kind == "paragraph":
            rendered.append(f'<p style="{PAR}">{paragraph(block)}</p>')
            has_text = True
        elif kind == "quote":
            rendered.append(f'<section style="{QUOTE}">{cleaned(block.get("text"), "quote.text")}</section>')
            has_text = True
        elif kind == "divider":
            rendered.append(LINE)
        else:
            raise ValueError(f"unsupported block type: {kind}")
    if not has_text:
        raise ValueError("article needs at least one content block")
    ending = cleaned(data.get("ending", ""), "ending", allow_empty=True)
    template = (ROOT / "assets" / "article-template.html").read_text(encoding="utf-8")
    if not subtitle:
        template = template.replace(SUBTITLE_FIELD, "")
    fields = {
        "VOL": vol, "TITLE": title, "SUBTITLE": subtitle,
        "DATE_CATEGORY": f"{stamp} · {category}", "BODY_HTML": "\n".join(rendered),
        "ENDING_HTML": f'<section style="{QUOTE}">E N D　{ending}</section>' if ending else ""
    }
    return TOKEN.sub(lambda m: fields[m.group(1)], template)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        result = render(json.loads(args.input.read_text(encoding="utf-8")))
    except (ValueError, KeyError, TypeError, OSError) as e:
        parser.exit(1, f"Render failed: {e}\n")
    if args.output.resolve() == args.input.resolve():
        parser.exit(1, "Input and output must be different files.\n")
    if args.output.exists():
        parser.exit(1, "Output already exists; choose a new filename.\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(result, encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
