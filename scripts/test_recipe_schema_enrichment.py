#!/usr/bin/env python3
"""Regression tests for multilingual Recipe JSON-LD enrichment."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
MODULE = runpy.run_path(str(SCRIPTS / "enhance-recipe-schema.py"), run_name="recipe_schema_enrichment_tests")
enrich = MODULE["enrich_from_visible_content"]


class RecipeSchemaEnrichmentTests(unittest.TestCase):
    def test_russian_prep_cook_and_total_times_are_extracted(self) -> None:
        html = """
        <div class="recipe-meta">
          <span>Подготовка: 20 мин</span>
          <span>Готовка: 30 мин</span>
          <span>8 порций</span>
        </div>
        <h2>Ингредиенты</h2><ul><li>Курица</li></ul>
        <h2>Приготовление</h2><ol><li>Обжарьте курицу.</li></ol>
        """
        node = {}
        enrich(node, html, Path("ru/article/example.html"))
        self.assertEqual(node.get("prepTime"), "PT20M")
        self.assertEqual(node.get("cookTime"), "PT30M")
        self.assertEqual(node.get("totalTime"), "PT50M")
        self.assertEqual(node.get("recipeYield"), "8 servings")
        self.assertEqual(len(node.get("recipeIngredient", [])), 1)
        self.assertEqual(len(node.get("recipeInstructions", [])), 1)


if __name__ == "__main__":
    unittest.main()
