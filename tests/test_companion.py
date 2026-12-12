import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np

from turbovec_companion import embed, load_catalog, stable_id, tokens


class TestEmbeddings(unittest.TestCase):
    def test_accent_folding_and_stopwords(self):
        self.assertEqual(tokens("Ácidos húmicos en el café"), ["acidos", "humicos", "cafe"])

    def test_deterministic_normalized(self):
        a, b = embed(["sigatoka negra en plátano"]), embed(["sigatoka negra en plátano"])
        self.assertTrue(np.allclose(a, b))
        self.assertAlmostEqual(float(np.linalg.norm(a[0])), 1.0, places=5)

    def test_dim_must_be_multiple_of_8(self):
        with self.assertRaises(ValueError):
            embed(["x"], dim=7)


class TestCatalog(unittest.TestCase):
    def _csv(self, rows):
        fh = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        w = csv.DictWriter(fh, fieldnames=["tema", "titulo", "doi", "idioma", "palabras_clave"])
        w.writeheader(); w.writerows(rows); fh.close()
        return fh.name

    def test_stable_id_and_duplicate_doi_fails_closed(self):
        self.assertEqual(stable_id("10.5281/zenodo.1"), stable_id("10.5281/zenodo.1"))
        path = self._csv([
            {"tema": "Café", "titulo": "A", "doi": "10.1/x", "idioma": "spa", "palabras_clave": ""},
            {"tema": "Café", "titulo": "B", "doi": "10.1/x", "idioma": "spa", "palabras_clave": ""},
        ])
        with self.assertRaises(ValueError):
            load_catalog(path)


if __name__ == "__main__":
    unittest.main()
