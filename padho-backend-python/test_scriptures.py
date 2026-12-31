"""Quotes must be word for word, whatever the AI writes as a reference."""

from unicodedata import normalize

import pytest

from scriptures import _verses, BOOKS, FOLDER, NUMBERED, TRANSLATIONS, around, find, note, themes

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
        "jainism": ("1", "https://archive.org/details/gainastras02jaco"),
        "science": ("1", "https://pubmed.ncbi.nlm.nih.gov/20668659/"),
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
    for perspective in ("sikhism", "zoroastrianism", "jainism", "science"):
        listed = themes(perspective)
        assert len(listed) > 35
        assert all(find(perspective, reference) and theme for reference, theme in listed)
    assert themes("islam") == []


def test_jain_verses_and_findings_name_their_source():
    verse, finding = find("jainism", "1"), find("science", "1")
    assert (verse["ref"], verse["by"]) == ("Uttaradhyayana 1:9", "Hermann Jacobi, 1895")
    assert (finding["ref"], finding["by"]) == ("Holt-Lunstad et al., 2010", "PLoS medicine")
    assert note("science", "1")["text"].startswith("Background:")
    # The sentence shown stands in the summary, so readers can see what comes before and after it
    for number, row in _verses("science").items():
        if comment := note("science", number):
            assert row[2][:40] in " ".join(comment["text"].split()), row[0]


# ── Translations by people ───────────────────────────────────────────────────

def test_translations_come_from_people_and_name_them():
    verse = find("islam", "94:5", "Hindi")
    assert verse["translation"] == "निःसंदेह हर कठिनाई के साथ एक आसानी है।"
    assert verse["translator"] == "Azizul Haq Al-Omari, QuranEnc.com 1.1.5"
    assert find("christianity", "Matthew 5:9", "Marathi")["translation"].startswith("जे शांती करणारे ते धन्य आहेत")
    assert find("hinduism", "18:66", "Tamil")["translation"].startswith("எல்லா அறங்களையும்")
    assert "translation" not in find("islam", "94:5")
    assert "translation" not in find("islam", "94:5", "Marathi")  # nobody's translation is stored
    assert "translation" not in find("judaism", "Exodus 20:13", "Hindi")


@pytest.mark.parametrize("perspective, code", [(p, code) for p, all in TRANSLATIONS.items() for code, _ in all.values()])
def test_every_translation_belongs_to_the_same_verses(perspective, code):
    from scriptures import _rows
    translated = {row[0].lower() for row in _rows(f"{perspective}.{code}") if row[1]}
    known = set(_verses(perspective))
    # Bibles count a handful of verses differently
    assert len(translated - known) <= (40 if perspective == "christianity" else 0)
    assert len(translated & known) >= (0.85 if perspective == "hinduism" else 0.99) * len(known)


def test_footnotes_come_with_the_translation():
    assert "[1]" in find("islam", "2:153", "Urdu")["translation"] and find("islam", "2:153", "Urdu")["footnotes"].startswith("[1]")


# ── In Latin letters ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("perspective, reference, latin", [
    ("islam", "1:2", "Al-ḥamdu lillāhi rabbi l-ʿālamīna"),
    ("islam", "1:7", "Ṣirāṭa lladhīna anʿamta ʿalayhim ghayri l-maghḍūbi ʿalayhim walā ḍ-ḍāllīna"),
    ("islam", "20:1", "Bismi llāhi r-raḥmāni r-raḥīmi\nṬā hā"),
    ("islam", "13:28", "Alladhīna āmanū wataṭmaʾinnu qulūbuhum bidhikri llāhi alā bidhikri llāhi taṭmaʾinnu l-qulūbu"),
    ("judaism", "Genesis 1:1", "Bereshit bara elohim et hashamayim ve'et ha'arets"),
    ("judaism", "Deuteronomy 6:4", "Shema yisra'el Adonai elohenu Adonai eḥad"),
    ("hinduism", "2:47", "karmaṇy-evādhikāras te mā phaleṣhu kadāchana\nmā karma-phala-hetur bhūr mā te saṅgo ’stvakarmaṇi"),
])
def test_originals_can_be_read_in_latin_letters(perspective, reference, latin):
    assert find(perspective, reference)["latin"] == latin


# ── Around a verse ───────────────────────────────────────────────────────────

def test_a_passage_is_shown_among_its_neighbours():
    page = around("christianity", "matthew 5:9", "Hindi")
    assert [verse["ref"] for verse in page["verses"]] == [f"Matthew 5:{number}" for number in range(6, 13)]
    assert [verse["ref"] for verse in page["verses"] if verse["here"]] == ["Matthew 5:9"]
    assert all(verse["translation"] for verse in page["verses"])
    assert "beatitude" in page["note"]["text"] and page["note"]["by"] == "Tyndale Open Study Notes"

    assert [verse["ref"] for verse in around("islam", "94:5-6")["verses"]] == [f"94:{n}" for n in range(2, 9)]
    assert [verse["ref"] for verse in around("hinduism", "2:72")["verses"]] == ["2:69", "2:70", "2:71", "2:72"]  # the chapter ends
    assert around("islam", "300:1") is None


def test_the_key_of_a_passage_leads_back_to_it():
    for perspective, reference in (("islam", "2:285-286"), ("judaism", "1 Samuel 16:7"), ("buddhism", "183-185"), ("sikhism", "3")):
        passage = find(perspective, reference)
        assert find(perspective, passage["key"]) == passage
        assert around(perspective, passage["key"])["verses"]


def test_a_comment_belongs_to_its_verse():
    assert note("islam", "2:3") == note("islam", "2:5")  # one comment on several verses
    assert "Rabbi Akiva" in note("judaism", "Leviticus 19:18")["text"]
    assert note("judaism", "Psalms 23:1") is None  # Rashi is only stored for the Torah
    assert note("buddhism", "5") is None


def test_the_hymn_around_a_verse_of_the_granth():
    before, verse, after = around("sikhism", ONE_FATHER)["verses"]
    assert verse["here"] and not before["here"] and before["original"] and after["latin"]


def test_all_files_are_used():
    from scriptures import LATIN, NOTES
    names = {*BOOKS, *(f"{p}.{code}" for p, all in TRANSLATIONS.items() for code, _ in all.values()), "sikhism.around"}
    names |= {f"{p}.latin" for p in LATIN} | {f"{p}.notes" for p in NOTES}
    assert {file.name.removesuffix(".tsv.gz") for file in FOLDER.iterdir()} == names
    assert set(NUMBERED) < set(BOOKS)
