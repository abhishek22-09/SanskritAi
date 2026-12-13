import sqlite3
from contextlib import contextmanager
from app.config import settings

SEED_SHLOKAS = [
    {
        "title": "Gayatri Mantra",
        "sanskrit_text": "ॐ भूर्भुवः स्वः तत्सवितुर्वरेण्यं भर्गो देवस्य धीमहि धियो यो नः प्रचोदयात्",
        "transliteration": "om bhūr bhuvaḥ svaḥ tat savitur vareṇyaṃ bhargo devasya dhīmahi dhiyo yo naḥ pracodayāt",
        "meaning": "We meditate upon the divine effulgence of Lord Savitr; may He illuminate our intellect.",
        "difficulty": "Beginner",
        "reference_audio_path": None,
    },
    {
        "title": "Shanti Mantra (Asato Ma)",
        "sanskrit_text": "असतो मा सद्गमय तमसो मा ज्योतिर्गमय मृत्योर्मा अमृतं गमय",
        "transliteration": "asato mā sadgamaya tamaso mā jyotirgamaya mṛtyormā amṛtaṃ gamaya",
        "meaning": "Lead us from the unreal to the real, from darkness to light, from mortality to immortality.",
        "difficulty": "Beginner",
        "reference_audio_path": None,
    },
    {
        "title": "Vakratunda Mahakaya",
        "sanskrit_text": "वक्रतुण्ड महाकाय सूर्यकोटि समप्रभ निर्विघ्नं कुरु मे देव सर्वकार्येषु सर्वदा",
        "transliteration": "vakratuṇḍa mahākāya sūryakoṭi samaprabha nirvighnaṃ kuru me deva sarvakāryeṣu sarvadā",
        "meaning": "O Lord Ganesha of curved trunk and immense form, with the brilliance of a crore suns, please remove obstacles from all my endeavors always.",
        "difficulty": "Intermediate",
        "reference_audio_path": None,
    },
    {
        "title": "Bhagavad Gita 2.47",
        "sanskrit_text": "कर्मण्येवाधिकारस्ते मा फलेषु कदाचन मा कर्मफलहेतुर्भूर्मा ते सङ्गोऽस्त्वकर्मणि",
        "transliteration": "karmaṇyevādhikāraste mā phaleṣu kadācana mā karmaphalaheturbhūrmā te saṅgo'stvakarmaṇi",
        "meaning": "You have a right to perform your prescribed duties, but never to the fruits of your actions.",
        "difficulty": "Advanced",
        "reference_audio_path": None,
    },
    {
        "title": "Mahamrityunjaya Mantra",
        "sanskrit_text": "ॐ त्र्यम्बकं यजामहे सुगन्धिं पुष्टिवर्धनम् उर्वारुकमिव बन्धनान्मृत्योर्मुक्षीय माऽमृतात्",
        "transliteration": "om tryambakaṃ yajāmahe sugandhiṃ puṣṭivardhanam urvārukamiva bandhanān mṛtyormukṣīya mā'mṛtāt",
        "meaning": "We worship the three-eyed Lord Shiva who is fragrant and nourishes all beings; may He liberate us from death for the sake of immortality.",
        "difficulty": "Intermediate",
        "reference_audio_path": None,
    },
    {
        "title": "Saraswati Vandana",
        "sanskrit_text": "या कुन्देन्दुतुषारहारधवला या शुभ्रवस्त्रावृता या वीणावरदण्डमण्डितकरा या श्वेतपद्मासना या ब्रह्माच्युतशङ्करप्रभृतिभिर्देवैः सदा वन्दिता सा मां पातु सरस्वती भगवती निःशेषजाड्यापहा",
        "transliteration": "yā kundendutuṣārahāradhavalā yā śubhravastrāvṛtā yā vīṇāvaradaṇḍamaṇḍitakarā yā śvetapadmāsanā yā brahmācyutaśaṅkaraprabhṛtibhirdevaiḥ sadā vanditā sā māṃ pātu sarasvatī bhagavatī niḥśeṣajāḍyāpahā",
        "meaning": "May Goddess Saraswati, pure white like jasmine, moon, and snow, adorned with the veena and seated on a white lotus, worshipped by Brahma, Vishnu, and Shiva, protect me and remove all ignorance.",
        "difficulty": "Advanced",
        "reference_audio_path": None,
    },
    {
        "title": "Guru Brahma Guru Vishnu",
        "sanskrit_text": "गुरुर्ब्रह्मा गुरुर्विष्णुः गुरुर्देवो महेश्वरः गुरुः साक्षात् परं ब्रह्म तस्मै श्री गुरवे नमः",
        "transliteration": "gururbrahmā gururviṣṇuḥ gururdevo maheśvaraḥ guruḥ sākṣāt paraṃ brahma tasmai śrī gurave namaḥ",
        "meaning": "The Guru is Brahma, the Guru is Vishnu, the Guru is Lord Maheshwara; the Guru is verily the Supreme Brahman. Salutations to that revered Guru.",
        "difficulty": "Beginner",
        "reference_audio_path": None,
    },
    {
        "title": "Bhagavad Gita 2.48",
        "sanskrit_text": "योगस्थः कुरु कर्माणि सङ्गं त्यक्त्वा धनञ्जय सिद्ध्यसिद्ध्योः समो भूत्वा समत्वं योग उच्यते",
        "transliteration": "yogasthaḥ kuru karmāṇi saṅgaṃ tyaktvā dhanañjaya siddhyasiddhyoḥ samo bhūtvā samatvaṃ yoga ucyate",
        "meaning": "Steadfast in yoga, perform your actions, abandoning attachment, O Arjuna, and remaining balanced in success and failure; such equanimity is called yoga.",
        "difficulty": "Intermediate",
        "reference_audio_path": None,
    },
    {
        "title": "Ganesh Mantra",
        "sanskrit_text": "ॐ गं गणपतये नमः",
        "transliteration": "om gaṃ gaṇapataye namaḥ",
        "meaning": "Salutations to Lord Ganesha, the remover of obstacles and lord of auspicious beginnings.",
        "difficulty": "Beginner",
        "reference_audio_path": None,
    },
    {
        "title": "Hanuman Chalisa Opening Doha",
        "sanskrit_text": "श्रीगुरु चरन सरोज रज निज मनु मुकुरु सुधारि बरनउँ रघुबर बिमल जसु जो दायकु फल चारि बुद्धिहीन तनु जानिके सुमिरौं पवनकुमार बल बुधि बिद्या देहु मोहिं हरहु कलेस बिकार",
        "transliteration": "śrīguru carana saroja raja nija manu mukuru sudhāri baranauṃ raghubara bimala jasu jo dāyaku phala cāri buddhihīna tanu jānike sumirauṃ pavanakumāra bala budhi bidyā dehu mohiṃ harahu kalesa bikāra",
        "meaning": "Cleansing the mirror of my mind with the dust of the Guru's lotus feet, I describe the pure glory of Shri Rama, bestower of the four fruits of life. Knowing myself to be devoid of wisdom, I meditate on the Son of the Wind; grant me strength, wisdom, and knowledge, and remove all afflictions and impurities.",
        "difficulty": "Intermediate",
        "reference_audio_path": None,
    },
]


@contextmanager
def get_db_connection():
    conn = sqlite3.connect(settings.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS shlokas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                sanskrit_text TEXT NOT NULL,
                transliteration TEXT NOT NULL,
                meaning TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                reference_audio_path TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shloka_id INTEGER NOT NULL,
                audio_path TEXT NOT NULL,
                recognized_text TEXT NOT NULL,
                overall_score REAL NOT NULL,
                text_accuracy_score REAL NOT NULL,
                fluency_score REAL NOT NULL,
                character_error_rate REAL NOT NULL DEFAULT 0.0,
                akshara_error_rate REAL NOT NULL DEFAULT 0.0,
                errors_json TEXT NOT NULL,
                feedback_json TEXT NOT NULL,
                audio_metrics_json TEXT NOT NULL DEFAULT '{}',
                alignment_json TEXT NOT NULL DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (shloka_id) REFERENCES shlokas (id)
            )
            """
        )

        # Safe column migration for existing DBs
        existing_cols = {
            row["name"]
            for row in cursor.execute("PRAGMA table_info(attempts)").fetchall()
        }
        migrations = {
            "character_error_rate": "REAL NOT NULL DEFAULT 0.0",
            "akshara_error_rate": "REAL NOT NULL DEFAULT 0.0",
            "audio_metrics_json": "TEXT NOT NULL DEFAULT '{}'",
            "alignment_json": "TEXT NOT NULL DEFAULT '[]'",
        }
        for col_name, col_def in migrations.items():
            if col_name not in existing_cols:
                cursor.execute(f"ALTER TABLE attempts ADD COLUMN {col_name} {col_def}")

        existing_titles = {
            row["title"]
            for row in cursor.execute("SELECT title FROM shlokas").fetchall()
        }
        missing_shlokas = [
            s for s in SEED_SHLOKAS if s["title"] not in existing_titles
        ]
        if missing_shlokas:
            cursor.executemany(
                """
                INSERT INTO shlokas (
                    title, sanskrit_text, transliteration, meaning, difficulty, reference_audio_path
                ) VALUES (
                    :title, :sanskrit_text, :transliteration, :meaning, :difficulty, :reference_audio_path
                )
                """,
                missing_shlokas,
            )

        # Link bundled reference audio files if available on disk
        audio_bindings = {
            "Gayatri Mantra": "gayatri_mantra.wav",
            "Shanti Mantra (Asato Ma)": "asato_ma.wav",
            "Vakratunda Mahakaya": "vakratunda_mahakaya.wav",
            "Bhagavad Gita 2.47": "bhagavad_gita_2_47.wav",
            "Mahamrityunjaya Mantra": "mahamrityunjaya_mantra.wav",
            "Saraswati Vandana": "saraswati_vandana.wav",
            "Guru Brahma Guru Vishnu": "guru_brahma.wav",
            "Bhagavad Gita 2.48": "bhagavad_gita_2_48.wav",
            "Ganesh Mantra": "ganesh_mantra.wav",
            "Hanuman Chalisa Opening Doha": "hanuman_chalisa_doha.wav",
        }
        for title, filename in audio_bindings.items():
            wav_path = settings.REFERENCE_AUDIO_DIR / filename
            if wav_path.exists():
                cursor.execute(
                    """
                    UPDATE shlokas
                    SET reference_audio_path = ?
                    WHERE title = ? AND reference_audio_path IS NULL
                    """,
                    (f"/static/reference_audio/{filename}", title),
                )
