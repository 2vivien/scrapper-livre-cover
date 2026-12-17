"""Tests rapides : nommage, parsing, pertinence, scoring. Aucun reseau."""

import io
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cover_scraper.naming import clean_name, filename_for
from cover_scraper.parser import parse_line, parse_livres_file
from cover_scraper.scoring import save_as_jpeg, score_image, valid_size
from cover_scraper.sources.common import Candidate, similarity, title_variants


def _png(size=(800, 1200), color=(200, 30, 30), draw=False):
    img = Image.new("RGB", size, color)
    if draw:
        d = ImageDraw.Draw(img)
        for x in range(0, size[0], 40):
            d.line([(x, 0), (x, size[1])], fill=(0, 0, 0), width=3)
        for y in range(0, size[1], 40):
            d.line([(0, y), (size[0], y)], fill=(255, 255, 255), width=3)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


class TestNaming(unittest.TestCase):
    def test_title_only(self):
        self.assertEqual(filename_for("Le Secret"), "Le_Secret.jpg")

    def test_title_and_author(self):
        self.assertEqual(
            filename_for("Le Secret", "Rhonda Byrne"),
            "Le_Secret_Rhonda_Byrne.jpg",
        )

    def test_illegal_chars_and_accents(self):
        self.assertEqual(clean_name("Réfléchissez : devenir riche ?"),
                         "Réfléchissez_devenir_riche")

    def test_long_title_cut_on_word(self):
        name = clean_name("word " * 40)
        self.assertLessEqual(len(name), 110)
        self.assertFalse(name.endswith("_"))


class TestParser(unittest.TestCase):
    def test_empty_author_trailing_dash(self):
        self.assertEqual(parse_line("Le Secret - "), ("Le Secret", ""))

    def test_internal_hyphen_kept(self):
        self.assertEqual(
            parse_line("Post-quantique et guerre IA -"),
            ("Post-quantique et guerre IA", ""),
        )

    def test_title_author(self):
        self.assertEqual(parse_line("Le Secret - Rhonda Byrne"),
                         ("Le Secret", "Rhonda Byrne"))

    def test_comments_and_dupes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Livres.txt"
            path.write_text("# commentaire\nLe Secret - \nle secret - \n\n",
                            encoding="utf-8")
            self.assertEqual(parse_livres_file(path), [("Le Secret", "")])


class TestRelevance(unittest.TestCase):
    def test_exact_and_translated(self):
        self.assertGreaterEqual(similarity("Le Secret", "Le Secret"), 0.99)
        self.assertGreater(similarity("L'art de la guerre", "The Art of War"), 0.4)

    def test_wrong_books_stay_low(self):
        # Regressions reelles : autres livres contenant les memes mots.
        self.assertLess(
            similarity("Le Secret", "Le secret de l'Espadon - Tome 3"), 0.6)
        self.assertLess(
            similarity("La détermination, comment persévérer quand tu es "
                       "prêt à renoncer", "La détermination nominale"), 0.5)

    def test_variants(self):
        variants = title_variants("La détermination, comment persévérer")
        self.assertEqual(variants[0], "La détermination, comment persévérer")
        self.assertIn("La détermination", variants)

    def test_candidate(self):
        cand = Candidate("https://x/y.jpg", "Open Library", "Le Secret")
        self.assertEqual(cand.relevance, 0.0)


class TestScoring(unittest.TestCase):
    def test_valid_image(self):
        score = score_image(_png(draw=True), 250, 250)
        self.assertTrue(score.valid)
        self.assertGreater(score.score, 0)

    def test_too_small_rejected(self):
        self.assertFalse(score_image(_png(size=(50, 50)), 250, 250).valid)

    def test_small_cover_usable_as_fallback(self):
        score = score_image(_png(size=(180, 301), draw=True), 250, 250)
        self.assertFalse(score.valid)
        self.assertTrue(score.small)
        self.assertGreater(score.score, 0)

    def test_blank_rejected(self):
        self.assertFalse(score_image(_png(color=(255, 255, 255)), 250, 250).valid)

    def test_garbage_rejected(self):
        self.assertFalse(score_image(b"pas une image", 250, 250).valid)

    def test_save_and_resume_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.jpg"
            save_as_jpeg(_png(draw=True), path)
            self.assertEqual(valid_size(path, 250, 250), (800, 1200))


class TestAudiobookSources(unittest.TestCase):
    def test_itunes_upgrade(self):
        from cover_scraper.sources.itunes_audiobooks import upgrade_artwork

        url = "https://is1-ssl.mzstatic.com/image/thumb/Music118/v4/x/100x100bb.jpg"
        self.assertIn("1200x1200bb", upgrade_artwork(url))

    def test_audnexus_upgrade(self):
        from cover_scraper.sources.audnexus import upgrade_image

        self.assertIn(
            "_SL1200_", upgrade_image("https://m.media-amazon.com/images/I/a._SL500_.jpg")
        )
        self.assertIn("1200x1200", upgrade_image("https://example.com/500x500.jpg"))


class TestAudiobookRelevance(unittest.TestCase):
    def test_fuzzy_audiobook_rejected(self):
        from cover_scraper.config import Config
        from cover_scraper.sources.common import Candidate, filter_candidates

        cand = Candidate(
            url="https://example.com/x.jpg",
            source="iTunes Audiobook",
            doc_title="Princesse Grilda veut un crapaud",
        )
        kept = filter_candidates([cand], "Embrassez le crapaud", "", Config.from_env())
        self.assertEqual(kept, [])

    def test_exact_audiobook_kept(self):
        from cover_scraper.config import Config
        from cover_scraper.sources.common import Candidate, filter_candidates

        cand = Candidate(
            url="https://example.com/x.jpg",
            source="iTunes Audiobook",
            doc_title="Les Vertus de l'échec",
        )
        kept = filter_candidates(
            [cand], "Les vertus de l'échec", "", Config.from_env()
        )
        self.assertEqual(len(kept), 1)


if __name__ == "__main__":
    unittest.main()
