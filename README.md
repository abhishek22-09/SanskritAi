# AI-Powered Sanskrit Shloka Pronunciation Analyzer

An academic full-stack NLP and speech-processing web application that helps users practice and improve their Sanskrit shloka pronunciation using **local PyTorch Wav2Vec2 ASR inference** and **Librosa acoustic analysis**.

---

## Project Objectives

1. Provide a curated library of classical Sanskrit shlokas with Devanagari text, IAST transliteration, English meaning, and reference audio.
2. Record user recitations directly in the browser using the Web `MediaRecorder` API and 16-bit PCM WAV encoding.
3. Transcribe user audio locally using a pretrained Sanskrit Automatic Speech Recognition (ASR) model—without external speech-to-text APIs.
4. Evaluate pronunciation by combining Devanagari akshara/character alignment with Librosa acoustic fluency metrics.
5. Persist attempts and user recordings in SQLite for side-by-side playback comparison and progress tracking.

---

## Technology Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Axios, React Router
- **Backend:** Python, FastAPI, Uvicorn, Pydantic
- **AI / ML:** PyTorch (CUDA with CPU fallback), Hugging Face `transformers`
- **Pretrained ASR Model:** [`Harveenchadha/vakyansh-wav2vec2-sanskrit-sam-60`](https://huggingface.co/Harveenchadha/vakyansh-wav2vec2-sanskrit-sam-60) (~95M parameters, fine-tuned on ~60 hours of Sanskrit speech, native Devanagari output)
- **Audio Processing:** Librosa, SoundFile, NumPy, SciPy
- **Database:** SQLite (`backend/data/app.db`)

---

## System Architecture

```text
Browser (React + TypeScript + MediaRecorder -> 16-bit WAV)
   │
   ├── GET  /api/shlokas                  ──► SQLite (shlokas table)
   ├── GET  /static/reference_audio/*.wav ──► Local 16 kHz mono reference WAVs
   ├── POST /api/analyze                  ──► Librosa (16 kHz resample + features)
   │                                          + Local PyTorch Wav2Vec2 ASR
   │                                          + Devanagari Evaluator -> SQLite
   ├── GET  /api/results                  ──► Attempt history
   └── GET  /api/results/{id}/audio       ──► Saved user recording playback
```

---

## Pronunciation Evaluation Engine

1. **Devanagari Text Normalization:**
   - Unicode NFC normalization and punctuation/whitespace cleanup.
   - Maps phonetically equivalent Sanskrit forms (`ॐ` ↔ `ओम`, `ं` ↔ `म्`, `ऽ` removed) so valid realizations are not penalized.
   - Space-insensitive alignment to handle continuous *sandhi* / chanting without word-boundary false positives.
2. **Character & Akshara Alignment:**
   - Segments Devanagari into orthographic syllables (*aksharas*) and runs Levenshtein dynamic-programming alignment to identify substitutions, deletions, and insertions.
3. **Librosa Audio Analysis:**
   - Extracts total duration, active speech duration, speech-to-silence ratio, RMS energy (mean/std), YIN median pitch (`F0`) when voiced frames are reliable, and duration ratio relative to reference audio.
4. **Weighted Scoring (0–100):**
   - **Text Similarity Score (70% weight):** `60%` akshara-level similarity + `40%` character-level similarity.
   - **Audio Fluency Score (30% weight):** `40%` speech-to-silence ratio + `25%` RMS energy consistency + `35%` pacing ratio vs. reference.
   - **Overall Approximate Pronunciation Score:** `0.70 × Text Similarity + 0.30 × Audio Fluency`.

> **Academic Limitation Note:** ASR text comparison and Librosa acoustic metrics provide an *approximate* pronunciation and fluency estimate; they do not directly measure fine-grained articulatory features such as aspiration (*alpaprāṇa* vs. *mahāprāṇa*), exact vowel duration (*hrasva* vs. *dīrgha*), or retroflex vs. dental articulation.

---

## Shloka Library & Reference Audio

The database seeds **10 Sanskrit shlokas**, all **10** with 16 kHz mono reference WAVs (8 authentic human recitations from Wikimedia Commons / Internet Archive + 2 synthetic `edge-tts` recordings). See [`backend/data/reference_audio/SOURCES.md`](backend/data/reference_audio/SOURCES.md) for source URLs and attribution.

---

## Project Structure

```text
NLP_ABL/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, lifespan model load, CORS, static audio
│   │   ├── config.py            # Paths, model ID, 16 kHz sample rate
│   │   ├── database.py          # SQLite schema, safe migrations, 10-shloka seed
│   │   ├── models.py            # Pydantic request/response schemas
│   │   ├── routers/             # shlokas.py, analyze.py, results.py
│   │   └── services/            # asr_service.py, audio_processor.py, evaluator.py
│   ├── data/reference_audio/    # 16 kHz mono WAV reference files + SOURCES.md
│   ├── requirements.txt
│   ├── test_asr.py
│   ├── test_evaluator.py
│   └── test_api.py
├── frontend/
│   ├── src/
│   │   ├── api/client.ts
│   │   ├── components/          # Sidebar.tsx, AudioRecorder.tsx
│   │   ├── pages/               # Dashboard.tsx, ShlokaLibrary.tsx, PronunciationAnalyzer.tsx, Results.tsx
│   │   └── types/index.ts
│   ├── .env.example
│   └── package.json
├── Project_Documentation.pdf
└── README.md
```

---

## How to Run Locally

### 1. Backend (Python 3.10–3.12)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
# Install PyTorch (CUDA 12.4; or omit --index-url for CPU)
.\.venv\Scripts\pip.exe install torch --index-url https://download.pytorch.org/whl/cu124
.\.venv\Scripts\pip.exe install -r requirements.txt

# Start FastAPI server
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend (Node.js 18+)
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open `http://localhost:5173` in your browser.
