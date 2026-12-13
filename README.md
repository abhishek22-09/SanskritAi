# AI-Powered Sanskrit Shloka Pronunciation Analyzer

An academic full-stack NLP and speech-processing web application that helps users practice and improve their Sanskrit shloka pronunciation using **local PyTorch Wav2Vec2 ASR inference** and **Librosa acoustic analysis**.

**GitHub Repository:** https://github.com/iamab-06/SanskritAi

---

## 1. Project Objectives

1. Provide a curated library of **10 classical Sanskrit shlokas** with Devanagari text, IAST transliteration, English meaning, difficulty level, and reference audio.
2. Record user recitations directly in the browser using the Web `MediaRecorder` API and 16-bit PCM `.wav` encoding.
3. Transcribe user audio locally using a pretrained Sanskrit Automatic Speech Recognition (ASR) model—with **no external speech-to-text APIs**.
4. Evaluate pronunciation by combining Devanagari character/akshara alignment with Librosa acoustic fluency metrics.
5. Persist attempts, scores, alignment diffs, and user recordings in SQLite for side-by-side playback comparison and progress tracking.

---

## 2. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, Axios, React Router |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic |
| **AI / ML** | PyTorch (CUDA with CPU fallback), Hugging Face `transformers` |
| **Pretrained ASR Model** | [`Harveenchadha/vakyansh-wav2vec2-sanskrit-sam-60`](https://huggingface.co/Harveenchadha/vakyansh-wav2vec2-sanskrit-sam-60) (~95M parameters, fine-tuned on ~60h Sanskrit speech, native Devanagari CTC output) |
| **Audio Processing** | Librosa, SoundFile, NumPy, SciPy (16 kHz mono WAV pipeline) |
| **Database** | SQLite (`backend/data/app.db`) |

---

## 3. System Architecture

```text
Browser (React + TypeScript + MediaRecorder -> 16-bit PCM WAV)
   │
   ├── GET  /api/shlokas                  ──► SQLite (shlokas table: 10 seeded verses)
   ├── GET  /static/reference_audio/*.wav ──► Local 16 kHz mono reference WAVs (10/10)
   ├── POST /api/analyze                  ──► Librosa (16 kHz resample + acoustic metrics)
   │                                          + Local PyTorch Wav2Vec2 ASR (CUDA/CPU)
   │                                          + Devanagari Evaluator ──► SQLite
   ├── GET  /api/results                  ──► Saved attempt history (most recent first)
   ├── GET  /api/results/{id}             ──► Detailed attempt breakdown
   └── GET  /api/results/{id}/audio       ──► Saved user recording playback
```

---

## 4. Pronunciation Evaluation Engine

1. **Devanagari Text Normalization:**
   - Unicode NFC normalization and punctuation/whitespace cleanup.
   - Maps phonetically equivalent Sanskrit forms (`ॐ` → `ओम`, `ं` → `म्`, `ऽ` removed) so valid realizations are not penalized.
   - Space-insensitive alignment to handle continuous *sandhi* / chanting without word-boundary false positives.
2. **Character & Akshara Alignment:**
   - Segments Devanagari into orthographic syllables (*aksharas*) and runs Levenshtein dynamic-programming alignment to identify `equal`, `replace`, `delete`, and `insert` operations.
3. **Librosa Audio Analysis:**
   - Extracts total duration, active speech duration, speech-to-silence ratio, RMS energy (mean/std), YIN median pitch (`F0`) when voiced ratio ≥ 15%, and duration ratio relative to reference audio.
4. **Weighted Scoring (0–100):**
   - **Text Similarity Score (70% weight):** `60%` akshara-level similarity + `40%` character-level similarity.
   - **Audio Fluency Score (30% weight):** `40%` speech-to-silence ratio + `25%` RMS energy consistency + `35%` pacing ratio vs. reference.
   - **Overall Approximate Pronunciation Score:** `0.70 × Text Similarity + 0.30 × Audio Fluency`.

> **Academic Limitation Note:** CTC ASR text comparison and basic Librosa features provide an *approximate* pronunciation and fluency estimate; they do not directly measure subtle articulatory features such as aspiration (*alpaprāṇa* vs. *mahāprāṇa*), exact vowel duration (*hrasva* vs. *dīrgha*), or retroflexion.

---

## 5. Shloka Library & Reference Audio (10 / 10 Complete)

All 10 reference files in `backend/data/reference_audio/` are standardized to **16 kHz, mono, 16-bit PCM WAV**. Full attribution and links are in [`backend/data/reference_audio/SOURCES.md`](backend/data/reference_audio/SOURCES.md).

| # | Shloka | Filename | Duration | Source |
|---|---|---|---|---|
| 1 | Gayatri Mantra | `gayatri_mantra.wav` | 22.14 s | Wikimedia Commons |
| 2 | Shanti Mantra (Asato Ma) | `asato_ma.wav` | 8.74 s | Synthetic TTS (`edge-tts`) |
| 3 | Vakratunda Mahakaya | `vakratunda_mahakaya.wav` | 30.50 s | Internet Archive |
| 4 | Bhagavad Gita 2.47 | `bhagavad_gita_2_47.wav` | 13.80 s | Internet Archive |
| 5 | Mahamrityunjaya Mantra | `mahamrityunjaya_mantra.wav` | 17.95 s | Wikimedia Commons |
| 6 | Saraswati Vandana | `saraswati_vandana.wav` | 32.18 s | Internet Archive (CC BY-NC 2.5 IN) |
| 7 | Guru Brahma Guru Vishnu | `guru_brahma.wav` | 20.80 s | Wikimedia Commons |
| 8 | Bhagavad Gita 2.48 | `bhagavad_gita_2_48.wav` | 14.10 s | Internet Archive |
| 9 | Ganesh Mantra | `ganesh_mantra.wav` | 3.14 s | Synthetic TTS (`edge-tts`) |
| 10 | Hanuman Chalisa Opening Doha | `hanuman_chalisa_doha.wav` | 48.00 s | Internet Archive |

---

## 6. Backend API Endpoints

| Method & Path | Description |
|---|---|
| `GET /health` | Backend health, loaded model ID, and active device (`cuda` / `cpu`) |
| `GET /api/shlokas` | List all 10 shlokas |
| `GET /api/shlokas/{shloka_id}` | Get a single shloka (`404` if missing) |
| `POST /api/analyze` | Upload `shloka_id` + audio file; runs Librosa + ASR + Evaluator; saves attempt & WAV to SQLite |
| `GET /api/results` | List saved attempts sorted by most recent |
| `GET /api/results/{attempt_id}` | Get complete attempt details (`404` if missing) |
| `GET /api/results/{attempt_id}/audio` | Stream saved user recording with path-traversal protection (`404` if missing) |

---

## 7. Testing & Verification

- **ASR Model Evaluation (`backend/test_evaluator.py`):** Verified on 4 Sanskrit shloka recordings (`7.23%–25.76%` normalized CER, `74.7–90.3` overall scores, identical transcriptions on GPU and CPU).
- **Backend API Suite (`backend/test_api.py`):** Verified all endpoints, `400`/`404` error handling, SQLite persistence, user audio streaming, and HTTP `200` for all **10** reference `.wav` files.
- **Frontend Build (`npm run build`):** `tsc -b && vite build` passes with zero errors.

---

## 8. How to Run Locally

### Backend (Python 3.10–3.12)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install torch --index-url https://download.pytorch.org/whl/cu124
.\.venv\Scripts\pip.exe install -r requirements.txt

.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Frontend (Node.js 18+)
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open `http://localhost:5173` in your browser.
