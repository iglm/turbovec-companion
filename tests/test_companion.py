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

    def test_bit_width_3_and_invalid_rejected_before_index(self):
        # Upstream #561 (3-bit = worse 4-bit), #543 (invalid width risk),
        # #568 (no 1-bit): only measured widths 2 and 4 are accepted.
        from turbovec_companion import CatalogIndex, CorpusIndex
        doc = [{"id": 1, "texto": "hola", "titulo": "t", "fuente": "f"}]
        for bw in (0, 1, 3, 5):
            with self.assertRaises(ValueError):
                CatalogIndex([], bit_width=bw)
            with self.assertRaises(ValueError):
                CorpusIndex("x", "publico", doc, bit_width=bw)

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


class TestCorpora(unittest.TestCase):
    def test_private_export_refused_and_secret_rejected(self):
        from turbovec_companion import CorpusIndex, export_guard, ingest_markdown
        with tempfile.TemporaryDirectory() as td:
            good = Path(td) / "regla.md"
            good.write_text("# Regla\nHablar natural y explicar bien siempre.", encoding="utf-8")
            bad = Path(td) / "secreto.md"
            bad.write_text("# X\ntoken: abcdefgh12345678 no publicar", encoding="utf-8")
            docs, rejected = ingest_markdown([good, bad], "cerebro")
            self.assertEqual(rejected, 1)
            idx = CorpusIndex("cerebro", "privado", docs)
            manifest = idx.save(Path(td) / "idx")
            self.assertEqual(manifest["privacidad"], "privado")
            with self.assertRaises(PermissionError):
                export_guard(manifest)
            self.assertTrue(idx.search("hablar natural explicar", k=1))

    def test_csv_drops_personal_columns(self):
        from turbovec_companion import ingest_csv
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8") as fh:
            fh.write("CODIGO_SICA,NOMBRES_CAFICULTOR,VEREDA,VARIEDAD\n7673600001,Persona Ejemplo,Morroazul,Castillo\n")
            path = fh.name
        docs, _ = ingest_csv(Path(path), "distrito")
        self.assertNotIn("Persona Ejemplo", docs[0]["texto"])
        self.assertIn("Castillo", docs[0]["texto"])
