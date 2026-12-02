#!/usr/bin/env python3
"""Run a lightweight structural accessibility audit on every generated Hugo route."""
from __future__ import annotations

import json
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "hugo-preview"
MIGRATION_REPORT = ROOT / "hugo-site" / ".migration-report.json"
OUTPUT = ROOT / "hugo-site" / ".hugo-accessibility-audit.json"


class AccessibilityParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.direction = ""
        self.main_count = 0
        self.main_depth = 0
        self.h1_count = 0
        self.image_count = 0
        self.images_missing_alt = 0
        self.iframe_count = 0
        self.iframes_missing_title = 0
        self.button_count = 0
        self.buttons_missing_name = 0
        self.link_count = 0
        self.links_missing_name = 0
        self.form_control_count = 0
        self.form_controls_missing_label = 0
        self.labels_for: set[str] = set()
        self.ids: Counter[str] = Counter()
        self.duplicate_ids: list[str] = []
        self.interactive: list[dict[str, str]] = []
        self.warnings: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "html":
            self.lang = (a.get("lang") or "").strip()
            self.direction = (a.get("dir") or "").strip().lower()
        if a.get("id"):
            self.ids[a["id"]] += 1
            if self.ids[a["id"]] == 2:
                self.duplicate_ids.append(a["id"])
        if tag == "main":
            self.main_count += 1
            self.main_depth += 1
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "img" and self.main_depth:
            self.image_count += 1
            if not (a.get("alt") or "").strip() and a.get("aria-hidden") != "true":
                self.images_missing_alt += 1
            alt = (a.get("alt") or "").strip()
            if alt:
                for item in self.interactive:
                    item["text"] += " " + alt
        elif tag == "iframe":
            self.iframe_count += 1
            if not (a.get("title") or "").strip():
                self.iframes_missing_title += 1
        elif tag == "label" and a.get("for"):
            self.labels_for.add(a["for"])
        elif tag in {"input", "select", "textarea"}:
            if tag == "input" and (a.get("type") or "").lower() in {"hidden", "submit", "button", "reset"}:
                if (a.get("type") or "").lower() in {"submit", "button", "reset"} and not (a.get("value") or a.get("aria-label") or a.get("title")):
                    self.form_controls_missing_label += 1
                return
            self.form_control_count += 1
            if not (a.get("aria-label") or a.get("aria-labelledby") or a.get("title") or (a.get("id") and a["id"] in self.labels_for)):
                self.form_controls_missing_label += 1
        elif tag in {"a", "button"}:
            if tag == "a":
                self.link_count += 1
            else:
                self.button_count += 1
            self.interactive.append({
                "tag": tag,
                "text": "",
                "label": (a.get("aria-label") or a.get("title") or "").strip(),
                "has_name": "1" if (a.get("aria-label") or a.get("title") or "").strip() else "",
            })

    def handle_data(self, data: str) -> None:
        if data.strip():
            for item in self.interactive:
                item["text"] += " " + data.strip()

    def handle_endtag(self, tag: str) -> None:
        if tag == "main" and self.main_depth:
            self.main_depth -= 1
        if tag in {"a", "button"} and self.interactive:
            item = self.interactive.pop()
            if not item["has_name"] and not item["text"].strip():
                if item["tag"] == "a":
                    self.links_missing_name += 1
                else:
                    self.buttons_missing_name += 1


def route_output_path(url: str) -> Path:
    path = SITE / url.lstrip("/")
    return path / "index.html" if url.endswith("/") else path


def main() -> int:
    report = json.loads(MIGRATION_REPORT.read_text(encoding="utf-8"))
    counts: Counter[str] = Counter()
    hard_failures: list[dict[str, str]] = []
    warnings: list[dict[str, object]] = []
    for page in report["pages"]:
        route = page["url"]
        output = route_output_path(route)
        if not output.is_file():
            hard_failures.append({"route": route, "issue": "generated page missing"})
            continue
        parser = AccessibilityParser()
        parser.feed(output.read_text(encoding="utf-8"))
        expected_direction = "rtl" if page["language"] == "ar" else "ltr"
        if not parser.lang:
            hard_failures.append({"route": route, "issue": "html lang missing"})
        if parser.direction != expected_direction:
            hard_failures.append({"route": route, "issue": f"expected dir={expected_direction}, found {parser.direction or 'missing'}"})
        if parser.main_count != 1:
            hard_failures.append({"route": route, "issue": f"expected one main landmark, found {parser.main_count}"})
        if parser.images_missing_alt:
            hard_failures.append({"route": route, "issue": f"{parser.images_missing_alt} images missing alt text"})
        if parser.h1_count != 1:
            warnings.append({"route": route, "issue": f"expected one h1, found {parser.h1_count}"})
        if parser.iframes_missing_title:
            warnings.append({"route": route, "issue": f"{parser.iframes_missing_title} iframe(s) missing title"})
        if parser.buttons_missing_name:
            warnings.append({"route": route, "issue": f"{parser.buttons_missing_name} button(s) missing accessible name"})
        if parser.links_missing_name:
            warnings.append({"route": route, "issue": f"{parser.links_missing_name} link(s) missing accessible name"})
        if parser.form_controls_missing_label:
            warnings.append({"route": route, "issue": f"{parser.form_controls_missing_label} form control(s) missing label"})
        if parser.duplicate_ids:
            warnings.append({"route": route, "issue": "duplicate ids: " + ", ".join(parser.duplicate_ids[:5])})
        counts["routes"] += 1
        counts["images"] += parser.image_count
        counts["iframes"] += parser.iframe_count
        counts["forms_controls"] += parser.form_control_count
    result = {
        "routeCount": counts["routes"],
        "imageCount": counts["images"],
        "iframeCount": counts["iframes"],
        "formControlCount": counts["forms_controls"],
        "hardFailureCount": len(hard_failures),
        "warningCount": len(warnings),
        "hardFailures": hard_failures[:100],
        "warnings": warnings[:200],
    }
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if hard_failures:
        raise SystemExit(f"Accessibility structural audit failed: {len(hard_failures)} hard failure(s)")
    print("Hugo preview accessibility structural audit passed; non-blocking findings are recorded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
