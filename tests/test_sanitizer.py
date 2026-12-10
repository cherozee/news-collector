import unittest
from news_collector.sanitizer import (
    sanitize_text,
    extract_clean_paragraphs,
    count_words,
)


class TestSanitizer(unittest.TestCase):

    def test_removes_exact_ad_text(self):
        text = "This is a great story.\nArticle continues after this advertisement\nHere is the rest of the story."
        cleaned = sanitize_text(text)
        self.assertNotIn("Article continues after this advertisement", cleaned)
        self.assertIn("This is a great story.", cleaned)
        self.assertIn("Here is the rest of the story.", cleaned)

    def test_removes_ad_text_case_insensitive_and_in_middle_of_sentence(self):
        text = (
            "The team scored twenty points. ARTICLE CONTINUES AFTER THIS ADVERTISEMENT "
            "In the second half, they maintained their lead."
        )
        cleaned = sanitize_text(text)
        self.assertNotIn("ARTICLE CONTINUES AFTER THIS ADVERTISEMENT", cleaned)
        self.assertIn("The team scored twenty points.", cleaned)
        self.assertIn("In the second half, they maintained their lead.", cleaned)

    def test_removes_ad_text_with_trailing_punctuation(self):
        text = "Leading paragraph.\n\nArticle continues after this advertisement.\n\nNext paragraph."
        cleaned = sanitize_text(text)
        self.assertNotIn("Article continues after this advertisement", cleaned)
        self.assertNotIn("advertisement.", cleaned)
        self.assertIn("Leading paragraph.", cleaned)
        self.assertIn("Next paragraph.", cleaned)

    def test_extract_clean_paragraphs(self):
        raw = [
            "Paragraph one.",
            "Article continues after this advertisement",
            "   ",
            "Paragraph two with details.",
            "READ NEXT: Another related story",
        ]
        cleaned = extract_clean_paragraphs(raw)
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(cleaned[0], "Paragraph one.")
        self.assertEqual(cleaned[1], "Paragraph two with details.")

    def test_removes_photo_credits_and_captions(self):
        raw = [
            "INQUIRER FILE PHOTO",
            "The Philippine Senate opened discussions on the fiscal budget proposal on Thursday.",
            "(Philstar.com / File)",
            "CONTRIBUTED PHOTO",
            "Photo by Michael Varcas / The Philippine STAR",
            "In this file photo taken on November 15, officials gathered for the bilateral economic forum.",
            "Quinones UN Climate Conference in Antalya, Türkiye. UN News/Laura",
            "Lawmakers emphasized that health and education funding would be prioritized.",
            "The police released a photo of the recovered evidence to media representatives.",
        ]
        cleaned = extract_clean_paragraphs(raw)
        # Should drop the photo credits/captions and keep the 3 legitimate news sentences
        self.assertEqual(len(cleaned), 3)
        self.assertEqual(cleaned[0], "The Philippine Senate opened discussions on the fiscal budget proposal on Thursday.")
        self.assertEqual(cleaned[1], "Lawmakers emphasized that health and education funding would be prioritized.")
        self.assertEqual(cleaned[2], "The police released a photo of the recovered evidence to media representatives.")

    def test_removes_inline_photo_credits(self):
        text = "The treaty was signed in Paris (Photo by John Doe) during the bilateral summit."
        cleaned = sanitize_text(text)
        self.assertEqual(cleaned, "The treaty was signed in Paris during the bilateral summit.")

    def test_count_words(self):
        text = "The quick brown fox jumps over the lazy dog."
        self.assertEqual(count_words(text), 9)
        self.assertEqual(count_words(""), 0)
        self.assertEqual(count_words("   hello   world   "), 2)


if __name__ == "__main__":
    unittest.main()
