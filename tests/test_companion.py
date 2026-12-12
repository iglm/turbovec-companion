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


class TestRealBackendAndPrivacy(unittest.TestCase):
    def _docs(self):
        return [{"id": i + 1, "fuente": f"f{i}", "titulo": t, "texto": t}
                for i, t in enumerate([
                    "ácidos húmicos café suelo", "sigatoka negra plátano hoja",
                    "encalado cal dolomítica acidez", "broca del café grano",
                    "fertilización potasio banano"] * 4)]

    def test_private_refuses_external_embedder(self):
        from turbovec_companion import CorpusIndex
        class External:
            name = "api-externa"; is_local = False; dim = 384
            def embed(self, texts): return embed(texts)
        docs = self._docs()
        for n, d in enumerate(docs): d["id"] = n + 1
        with self.assertRaises(PermissionError):
            CorpusIndex("distrito", "privado", docs, embedder=External())

    def test_rerank_recall_and_manifest_embedder(self):
        import os, stat
        from turbovec_companion import CorpusIndex
        docs = self._docs()
        for n, d in enumerate(docs): d["id"] = n + 1; d["texto"] += " " + " ".join(f"termino{n}x{j}" for j in range(n + 1))
        idx = CorpusIndex("libros", "privado", docs, oversample=4)
        audit = idx.audit(["ácidos húmicos café", "sigatoka plátano"], k=5)
        self.assertGreaterEqual(audit["recall_at_k"], 0.9)
        with tempfile.TemporaryDirectory() as td:
            man = idx.save(Path(td) / "idx")
            self.assertEqual(man["embedder"], "hashing-es-en-v1")
            mode = stat.S_IMODE(os.stat(Path(td) / "idx" / "metadata.jsonl.gz").st_mode)
            self.assertEqual(mode, 0o600)

    def test_secret_variants_and_drop_cols(self):
        from turbovec_companion import ingest_csv, ingest_markdown
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "b.md"
            bad.write_text("# X\nAuthorization: Bearer abcdefghijklmnop1234", encoding="utf-8")
            docs, rejected = ingest_markdown([bad], "cerebro")
            self.assertEqual((docs, rejected), ([], 1))
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8") as fh:
            fh.write("CODIGO,CELULAR,PROPIETARIO,VEREDA\n1,3001234567,Persona,Morroazul\n"); path = fh.name
        docs, _ = ingest_csv(Path(path), "distrito")
        self.assertNotIn("3001234567", docs[0]["texto"])
        self.assertNotIn("Persona", docs[0]["texto"])


class TestUpstreamIssueGuards(unittest.TestCase):
    """Mitigations applied without waiting for the maintainer."""

    def _docs(self, n=40):
        temas = ["ácidos húmicos café suelo", "sigatoka negra plátano hoja",
                 "encalado cal dolomítica acidez", "broca café grano",
                 "fertilización potasio banano"]
        return [{"id": i + 1, "fuente": f"f{i}", "titulo": temas[i % 5],
                 "texto": temas[i % 5] + f" termino{i}"} for i in range(n)]

    def test_bit_width_3_1_and_invalid_rejected(self):  # #561 #568 #543
        from turbovec_companion import CorpusIndex
        for bits in (1, 3, 5, 16):
            with self.assertRaises(ValueError):
                CorpusIndex("x", "publico", self._docs(5), bit_width=bits)

    def test_weak_block_dim_rejected(self):  # #309
        from turbovec_companion import CorpusIndex
        with self.assertRaises(ValueError):
            CorpusIndex("x", "publico", self._docs(5), dim=104)

    def test_sidecar_gzip_ids_metadata_only_and_load(self):  # #425 #427 #572
        from turbovec_companion import CorpusIndex, load_metadata
        idx = CorpusIndex("libros", "publico", self._docs())
        with tempfile.TemporaryDirectory() as td:
            man = idx.save(Path(td) / "idx")
            self.assertEqual(man["metadata_format"], "jsonl.gz ids+metadata")
            self.assertTrue((Path(td) / "idx" / "metadata.jsonl.gz").exists())
            rows = load_metadata(Path(td) / "idx")
            self.assertEqual(len(rows), 40)
            self.assertEqual(set(rows[0]), {"id", "fuente", "titulo"})
            self.assertEqual(len(man["index_sha256"]), 64)

    def test_concurrent_search_serialized_no_deadlock(self):  # #569 #336
        import threading
        from turbovec_companion import CorpusIndex
        idx = CorpusIndex("libros", "publico", self._docs(200))
        out, errs = [], []
        def work():
            try:
                for _ in range(10):
                    out.append(idx.search("ácidos húmicos café", k=3)[0]["titulo"])
            except Exception as e:  # noqa: BLE001
                errs.append(e)
        threads = [threading.Thread(target=work) for _ in range(8)]
        for t in threads: t.start()
        for t in threads: t.join(timeout=30)
        self.assertFalse(any(t.is_alive() for t in threads))
        self.assertEqual(errs, [])
        self.assertEqual(len(out), 80)

    def test_catalog_rerank_and_slim_sidecar(self):  # #332 + #427
        from turbovec_companion import CatalogIndex, load_metadata
        rows = [{"id": i + 1, "titulo": t, "doi": f"10.1/{i}",
                 "tema": "Café", "idioma": "spa", "palabras_clave": "secreto-kw"}
                for i, t in enumerate(["ácidos húmicos café"] * 10 +
                                      ["sigatoka plátano"] * 10)]
        idx = CatalogIndex(rows)
        self.assertIn("húmicos", idx.search("ácidos húmicos café", k=1)[0]["titulo"])
        with tempfile.TemporaryDirectory() as td:
            idx.save(Path(td) / "idx")
            meta = load_metadata(Path(td) / "idx")
            self.assertNotIn("palabras_clave", meta[0])

    def test_param_types_and_k_validated_with_own_message(self):
        # 2.0 == 2 used to slip through; float dim died with TypeError;
        # search(k=-1) leaked the internal oversample ("got -4").
        from turbovec_companion import CorpusIndex, validate_index_params
        for dim, bits in [(384, 2.0), (384.0, 4), (384, True), ("384", 4)]:
            with self.assertRaises(ValueError):
                validate_index_params(dim, bits)
        validate_index_params(192, 4)  # block exactly 64: allowed (#309)
        with self.assertRaises(ValueError):
            validate_index_params(200, 4)  # weak block 8
        idx = CorpusIndex("libros", "publico", self._docs(20))
        with self.assertRaisesRegex(ValueError, "k debe ser entero"):
            idx.search("café", k=-1)
        with self.assertRaisesRegex(ValueError, "k debe ser entero"):
            idx.audit(["café"], k=0)
        self.assertEqual(idx.search("café", k=0), [])


class TestReconciliacion20261212(unittest.TestCase):
    """Fricciones reproducidas al reconciliar v0.4 local con GitHub."""

    def test_duplicate_doi_case_insensitive_fails_closed(self):
        # stable_id lowercases, so 10.1/X and 10.1/x are the same id;
        # load_catalog used to accept both and by_id kept only one.
        fh = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        w = csv.DictWriter(
            fh, fieldnames=["tema", "titulo", "doi", "idioma", "palabras_clave"])
        w.writeheader()
        w.writerow({"tema": "Café", "titulo": "A", "doi": "10.1/X",
                    "idioma": "spa", "palabras_clave": ""})
        w.writerow({"tema": "Café", "titulo": "B", "doi": "10.1/x",
                    "idioma": "spa", "palabras_clave": ""})
        fh.close()
        with self.assertRaises(ValueError):
            load_catalog(fh.name)

    def test_catalog_duplicate_ids_and_empty_fail_closed(self):
        from turbovec_companion import CatalogIndex
        row = {"id": 7, "titulo": "ácidos húmicos café", "doi": "10.1/a",
               "tema": "Café", "idioma": "spa", "palabras_clave": ""}
        with self.assertRaises(ValueError):
            CatalogIndex([row, dict(row, doi="10.1/b")])
        with self.assertRaises(ValueError):
            CatalogIndex([])

    def test_gitignore_blocks_indices_and_private_sidecars(self):
        # Privacy guard: indices/private sidecars never reach GitHub,
        # not even through a careless `git add -A` in a working copy.
        ignore = (Path(__file__).resolve().parent.parent / ".gitignore")
        patterns = {ln.strip() for ln in ignore.read_text(
            encoding="utf-8").splitlines() if ln.strip()
            and not ln.startswith("#")}
        for needed in ("*.tv", "indices/", "metadata.jsonl",
                       "metadata.jsonl.gz", "manifest.json", ".env", "*.npz"):
            self.assertIn(needed, patterns)


class TestHybrid20261212(unittest.TestCase):
    """Híbrido hashing+real: fusión RRF medida contra etiquetado."""

    def _docs(self, n=60):
        temas = ["ácidos húmicos café suelo leonardita",
                 "sigatoka negra plátano hoja racimo",
                 "encalado cal dolomítica acidez aluminio",
                 "broca café grano cereza insecto",
                 "fertilización potasio banano nutrición"]
        return [{"id": i + 1, "fuente": f"f{i}", "titulo": temas[i % 5],
                 "texto": temas[i % 5] + f" termino{i}"} for i in range(n)]

    def test_rrf_fuse_consensus_and_weights(self):
        from turbovec_companion import rrf_fuse
        # Consensus (2nd in both) beats a lone 1st place.
        fused = rrf_fuse([[1, 2, 3], [4, 2, 5]])
        self.assertEqual(fused[0], 2)
        # A heavier weight flips a mirrored tie to that side's top.
        self.assertEqual(rrf_fuse([[1, 2], [2, 1]])[0], 1)
        self.assertEqual(rrf_fuse([[1, 2], [2, 1]], weights=[1.0, 3.0])[0], 2)
        with self.assertRaises(ValueError):
            rrf_fuse([[1]], weights=[0])
        with self.assertRaises(ValueError):
            rrf_fuse([])

    def test_score_fuse_normalizes_and_fails_closed(self):
        from turbovec_companion import score_fuse
        fused = score_fuse([{1: 0.9, 2: 0.5, 3: 0.1}, {2: 100.0, 3: 0.0}])
        self.assertEqual(fused[0], 2)  # raw scale must not dominate
        with self.assertRaises(ValueError):
            score_fuse([{1: float("nan")}])

    def test_hybrid_index_search_and_ranks(self):
        from turbovec_companion import HashingEmbedder, HybridIndex
        idx = HybridIndex("libros", "publico", self._docs(),
                          embedders=[HashingEmbedder(), HashingEmbedder()],
                          pool=20)
        res = idx.search("ácidos húmicos café", k=3)
        self.assertEqual(len(res), 3)
        self.assertIn("húmicos", res[0]["titulo"])
        self.assertEqual(len(res[0]["rangos"]), 2)
        self.assertEqual(idx.search("café", k=0), [])

    def test_hybrid_private_refuses_external_side(self):
        from turbovec_companion import HashingEmbedder, HybridIndex
        class External:
            name = "api-externa"; is_local = False; dim = 384
            def embed(self, texts): return embed(texts)
        with self.assertRaises(PermissionError):
            HybridIndex("distrito", "privado", self._docs(10),
                        embedders=[HashingEmbedder(), External()])

    def test_disk_cache_roundtrip_hash_only(self):
        # Persistent cache: model identity + hash->vector, never text;
        # mode 0600; a second process serves from disk (0 model calls);
        # another model or a NaN-poisoned cache is refused.
        import os, stat
        from unittest.mock import patch
        import turbovec_companion.embeddings as emb_mod

        calls = {"n": 0}
        class FakeModel:
            def __init__(self, *a, **kw): pass
            def embed(self, texts):
                calls["n"] += len(list(texts))
                return iter(embed(list(texts)))
        texts = [f"ácidos húmicos café término{i}" for i in range(40)]
        with tempfile.TemporaryDirectory() as td:
            cache = str(Path(td) / "cache.npz")
            with patch.dict("sys.modules", {"fastembed": type(
                    "M", (), {"TextEmbedding": FakeModel})}):
                e1 = emb_mod.FastEmbedEmbedder(disk_cache=cache)
                v1 = e1.embed(texts)
                self.assertEqual(calls["n"], 40)
                e2 = emb_mod.FastEmbedEmbedder(disk_cache=cache)
                v2 = e2.embed(texts)
                self.assertEqual(calls["n"], 40)  # served from disk
                with self.assertRaises(ValueError):
                    emb_mod.FastEmbedEmbedder(model="otro-modelo",
                                              disk_cache=cache)
            self.assertTrue(np.allclose(v1, v2))
            self.assertEqual(stat.S_IMODE(os.stat(cache).st_mode), 0o600)
            with np.load(cache) as data:
                self.assertEqual(set(data.files), {"model", "keys", "vecs"})
                self.assertTrue(all(len(k) == 32 for k in data["keys"]))
