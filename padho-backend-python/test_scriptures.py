"""Quotes must be word for word, whatever the AI writes as a reference."""

from unicodedata import normalize

import pytest

from scriptures import BOOKS, find, themes

ONE_FATHER = next(number for number, theme in themes("sikhism") if "one humanity" in theme)


@pytest.mark.parametrize("perspective, reference, ref, original, english", [
    ("islam", "94:5-6", "94:5–6", "فَإِنَّ مَعَ ٱلْعُسْرِ يُسْرًا\nإِنَّ مَعَ ٱلْعُسْرِ يُسْرًا", "But lo! with hardship goeth ease, Lo! with hardship goeth ease;"),
    ("islam", "112:1", "112:1", "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ\nقُلْ هُوَ ٱللَّهُ أَحَدٌ", "Say: He is Allah, the One!"),
    ("hinduism", "2:47", "2:47", "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन।\nमा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि॥",
     "But thou hast only the right to work, but none to the fruit thereof. Let not then the fruit of thy action be thy motive; nor yet be thou enamored of inaction."),
    ("christianity", "Matthew 5:9", "Matthew 5:9", "", "Blessed are the peacemakers, for they shall be called children of God."),
    ("buddhism", "5", "5", "Na hi verena verāni,\nsammantīdha kudācanaṁ;\nAverena ca sammanti,\nesa dhammo sanantano.",
     "For never is hatred\nlaid to rest by hate,\nit’s laid to rest by love:\nthis is an ancient teaching."),
    ("judaism", "Exodus 20:13", "Exodus 20:13", "לֹא תִּרְצָח׃", "Thou shalt not murder."),
    ("sikhism", ONE_FATHER, "611, Guru Arjan Dev", "ਏਕੁ ਪਿਤਾ ਏਕਸ ਕੇ ਹਮ ਬਾਰਿਕ ਤੂ ਮੇਰਾ ਗੁਰ ਹਾਈ ॥",
     "There is one Father, and we are all children of the One; You are my Guru."),
    ("zoroastrianism", "48:7", "48:7", "", None),
])
def test_known_verses_are_word_for_word(perspective, reference, ref, original, english):
    passage = find(perspective, reference)
    assert passage["id"] == perspective and passage["ref"] == ref
    # Arabic and Hebrew signs can be stored in two orders that mean and look the same
    assert normalize("NFC", passage["original"]) == normalize("NFC", original)
    assert english is None or passage["english"] == english


@pytest.mark.parametrize("perspective, reference, ref", [
    ("islam", "Surah 2:286", "2:286"),
    ("islam", " 2 : 286 ", "2:286"),
    ("hinduism", "Bhagavad Gita 2.47", "2:47"),
    ("christianity", "psalm 23:1", "Psalms 23:1"),
    ("christianity", "1 Corinthians 13:4-7", "1 Corinthians 13:4–7"),
    ("christianity", "Luke 6:27–28", "Luke 6:27–28"),
    ("judaism", "Song of Solomon 8:6", "Song of Songs 8:6"),
    ("buddhism", "Dhammapada 183-185", "183–185"),
    ("buddhism", "17:223", "223"),  # chapter and verse, though the verses are numbered through
    ("zoroastrianism", "Yasna 30:2", "30:2"),
])
def test_references_are_understood_in_other_spellings(perspective, reference, ref):
    assert find(perspective, reference)["ref"] == ref


@pytest.mark.parametrize("perspective, reference", [
    ("islam", "2:287"), ("islam", "115:1"), ("islam", "0:0"), ("islam", ""), ("islam", "mercy"), ("islam", "2"),
    ("hinduism", "19:1"), ("christianity", "Hezekiah 3:16"), ("christianity", "Luke 17:36"), ("buddhism", "424"),
    ("judaism", "Matthew 5:9"), ("sikhism", "999"), ("science", "1:1"), ("jainism", "1:1"), ("islam", "9" * 5000),
])
def test_verses_that_do_not_exist_are_not_found(perspective, reference):
    assert find(perspective, reference) is None


def test_long_ranges_are_cut():
    assert find("christianity", "Matthew 5:3-12")["ref"] == "Matthew 5:3–6"
    assert find("islam", "2:285-300")["ref"] == "2:285–286"  # the chapter ends here
    assert find("islam", "2:282-285")["ref"] == "2:282"  # the longest verse in the Quran is enough
    assert find("islam", "2:286-1")["ref"] == "2:286"


def test_each_passage_says_who_translated_it_and_where_to_check_it():
    references = {
        "islam": ("2:285-286", "https://quran.com/2/285-286"), "hinduism": ("2:47", "https://heritage.iitk.ac.in/SBG/2.47"),
        "christianity": ("1 John 4:8", "https://www.biblegateway.com/passage/?search=1%20John%204%3A8&version=WEB"),
        "buddhism": ("183", "https://suttacentral.net/dhp183/en/sujato"),
        "judaism": ("1 Samuel 16:7", "https://www.sefaria.org/1_Samuel.16.7"),
        "sikhism": (ONE_FATHER, "https://www.sikhitothemax.org/ang?ang=611&source=G"),
        "zoroastrianism": ("30:2", "https://www.avesta.org/yasna/yasna.htm#y30"),
    }
    assert set(references) == set(BOOKS)
    for perspective, (reference, url) in references.items():
        passage = find(perspective, reference)
        assert passage["url"] == url
        assert passage["english"]
        assert bool(passage["by"]) == (perspective != "sikhism")  # an AI translated the Granth
        assert bool(passage["lang"]) == bool(passage["original"])
    # Sefaria counts the Ten Commandments differently, so the link opens the whole chapter
    assert find("judaism", "Exodus 20:15")["url"] == "https://www.sefaria.org/Exodus.20"


def test_a_passage_without_an_original_has_none():
    assert find("christianity", "Philippians 4:6-7")["original"] == ""
    assert find("zoroastrianism", "44:3-4")["original"] == ""


def test_speeches_have_both_quotation_marks():
    assert find("christianity", "Matthew 11:28")["english"].endswith("give you rest.”")  # goes on in verse 29
    assert find("christianity", "John 4:24")["english"].startswith("“God is spirit")  # began in verse 21


def test_theme_lists_lead_to_real_verses():
    for perspective in ("sikhism", "zoroastrianism"):
        listed = themes(perspective)
        assert len(listed) > 35
        assert all(find(perspective, reference) and theme for reference, theme in listed)
    assert themes("islam") == []
