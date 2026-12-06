#!/usr/bin/env python3
"""Unit tests for missing-vs-unlisted localized recipe page classification."""
from __future__ import annotations

import runpy
import tempfile
import unittest
from pathlib import Path

MODULE = runpy.run_path(str(Path(__file__).with_name("audit-i18n-content.py")), run_name="audit_i18n_content_tests")
classify = MODULE["classify_unlisted_page"]


class UnlistedPageClassificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_page(self, locale: str, slug: str, html: str) -> None:
        path = self.root / (f"recipes/{slug}.html" if locale == "en" else f"{locale}/article/{slug}.html")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8")

    def test_absent_file_is_missing(self) -> None:
        self.assertEqual(classify("ar", "missing", self.root), (None, "missing", ""))

    def test_existing_arabic_stub_is_policy_quarantined(self) -> None:
        html = '<html lang="ar" dir="rtl"><body>محتوى عربي</body></html>'
        self.write_page("ar", "existing", html)
        self.assertEqual(classify("ar", "existing", self.root), (None, "policy_stub", html))

    def test_english_duplicate_is_quarantined(self) -> None:
        html = ('<html lang="en"><head><meta name="robots" content="noindex,follow">'
                '<link rel="canonical" href="https://mrecipes.online/recipes/example.html">'
                '</head><body>English source</body></html>')
        self.write_page("fr", "example", html)
        self.assertEqual(classify("fr", "example", self.root), (None, "quarantined", html))

    def test_complete_translation_outside_sitemap_is_pending_review(self) -> None:
        html = '''<html lang="fr"><body><main>
        <h2>Ingrédients et préparation</h2>
        <p>Une recette française complète avec des ingrédients courants et une méthode détaillée pour préparer un repas maison savoureux.</p>
        <p>Préparez les produits, faites cuire doucement, mélangez les ingrédients et vérifiez l'assaisonnement avant de servir. Répétez les étapes avec soin pour obtenir une texture régulière et un résultat équilibré.</p>
        <script type="application/ld+json">{"@type":"Recipe","name":"Recette complète","recipeIngredient":["1 tasse de farine"],"recipeInstructions":[{"@type":"HowToStep","text":"Mélangez et faites cuire."}]}</script>
        </main></body></html>'''
        self.write_page("fr", "example", html)
        self.assertEqual(classify("fr", "example", self.root), (None, "pending_review", html))

    def test_existing_locale_draft_is_reported_as_draft(self) -> None:
        html = '<html lang="fr" dir="ltr"><body><main>Version en relecture.</main></body></html>'
        path = self.root / "localization-drafts" / "example" / "fr.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8")
        self.assertEqual(classify("fr", "example", self.root), (None, "draft", html))


if __name__ == "__main__":
    unittest.main()
