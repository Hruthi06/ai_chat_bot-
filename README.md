# MathGenius AI

**Your Intelligent Mathematics, Logic & Reasoning Assistant.**

MathGenius AI is a full-stack AI-powered mathematical and logical reasoning web application combining Google Gemini AI (`google-genai` SDK), a deterministic SymPy computation & verification engine, a propositional logic and sequence reasoning engine, interactive Plotly graphing, a scientific calculator, image-based question solving, and an adaptive practice mode.

---

## Key Features

### Mathematics & Computation
- **AI Mathematical Chatbot**: Natural language & notation queries with step-by-step tutoring (**Learning Mode**) or concise answers (**Quick Answer Mode**).
- **SymPy Computation Engine**: Safe symbolic/numerical evaluation (no `eval()`) across Arithmetic, Percentages, Fractions, Algebra (linear, quadratic, polynomial, systems, inequalities), Trigonometry, Calculus (differentiation, indefinite/definite integrals, limits), Linear Algebra (matrices, determinants, inverses, eigenvalues), and Statistics.
- **Honest Verification**: Independent substitution checks, reverse differentiation for integrals, finite-difference checks for derivatives, and matrix identity checks. Answers are only marked verified when verification executes and passes.
- **Scientific Calculator & Symbolic Solver**: Full scientific keypad (`sin`, `cos`, `tan`, `log₁₀`, `ln`, `√`, `xⁿ`, `n!`, `π`, `e`, `ANS`) + Symbolic Math & Matrix Lab.
- **Interactive Graphing**: Multi-curve plotting with Plotly.js, zoom, pan, hover coordinates, domain configuration, and discontinuity/asymptote handling (`1/x`, `tan(x)`).
- **KaTeX Equation Rendering**: Crisp inline and block mathematical typography with graceful fallback.

### Logic & Reasoning Studio
- **Domain Modes**: Switch seamlessly between **Mathematics**, **Logic & Reasoning**, and **Mixed Problem Solving**.
- **8 Reasoning Categories**: Logical Reasoning, Analytical Reasoning, Verbal Reasoning, Numerical Reasoning, Quantitative Aptitude, Brain Teasers, Critical Thinking, and Visual Reasoning.
- **Multiple-Choice Analysis**: Enter Options A–F for structured option-by-option evaluation and elimination.
- **Deterministic Truth Table Lab**: Exhaustive truth tables, tautology/contradiction/contingency classification, logical equivalence, contrapositive/converse/inverse, and deductive entailment checks.
- **Number Series Analyzer**: Validates arithmetic, geometric, higher-order difference, Fibonacci, shifted-square, and alternating rules against all terms and flags ambiguity.

### Image Input, Practice & UX
- **Image-Based Questions**: Upload JPEG, PNG, or WebP screenshots or handwritten problems for vision extraction, uncertainty flagging, and SymPy verification.
- **Practice Mode**: 15 Math & Reasoning topics across Beginner, Intermediate, and Advanced difficulties with hints, interactive checking, explanations, and local attempt tracking.
- **Local Chat History**: Create, rename, delete, search, and reopen conversations stored in `localStorage`.
- **Light & Dark Themes**: Clean light theme by default with instant dark mode toggle.

---

## Technology Stack

- **Frontend**: React 19, Vite, Tailwind CSS v4, Lucide React, Axios, KaTeX, Plotly.js (`plotly.js-dist-min`)
- **Backend**: Python 3.14, FastAPI, Uvicorn, SymPy, NumPy, Pydantic v2, Pillow
- **AI**: Google Gemini API via the official `google-genai` SDK (configurable via `GEMINI_MODEL` environment variable)

---

## Project Structure

```text
MathGenius-AI/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI entrypoint, CORS, rate limiting, /api/health
│   │   ├── config.py              # Environment configuration loader
│   │   ├── prompts/
│   │   │   └── math_prompt.py     # Structured prompts for chat, reasoning, vision, practice
│   │   ├── routes/
│   │   │   ├── chat.py            # POST /api/chat
│   │   │   ├── solve.py           # POST /api/solve, /api/calculate, /api/explain
│   │   │   ├── graph.py           # POST /api/graph
│   │   │   ├── image.py           # POST /api/image-question
│   │   │   ├── practice.py        # POST /api/practice, /api/practice/check
│   │   │   ├── verify.py          # POST /api/verify
│   │   │   └── reasoning.py       # POST /api/reasoning/{solve,hint,truth-table,sequence}
│   │   ├── schemas/
│   │   │   ├── requests.py
│   │   │   └── responses.py
│   │   ├── services/
│   │   │   ├── ai_service.py      # Google GenAI SDK integration & error mapping
│   │   │   ├── math_engine.py     # SymPy mathematical computation engine
│   │   │   ├── reasoning_engine.py# Logic truth tables, sequences, ordering solver
│   │   │   ├── verification.py    # Independent symbolic & numerical verification
│   │   │   ├── graph_service.py   # Safe NumPy/SymPy curve sampling
│   │   │   ├── image_service.py   # Image validation + multimodal vision pipeline
│   │   │   └── practice_service.py# AI + SymPy algorithmic practice & checking
│   │   └── utils/
│   │       ├── parser.py          # Restricted SymPy parser (no eval())
│   │       └── validation.py      # Input guards, timeouts, Pillow image verification
│   ├── tests/
│   │   └── test_mathgenius.py     # Pytest backend & API test suite
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── public/favicon.svg
│   ├── src/
│   │   ├── components/            # Reusable UI, KaTeX, Plotly, Calculator, Sidebar
│   │   ├── hooks/                 # useTheme, useConversations
│   │   ├── pages/                 # Chat, Reasoning, Calculator, Graph, Practice, Settings
│   │   ├── services/api.js        # Backend API client
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── start-dev.ps1                  # Windows launcher for backend + frontend
├── .gitignore
└── README.md
```

---

## Setup & Installation

### Prerequisites
- **Python 3.11+** (tested on Python 3.14)
- **Node.js 18+** and **npm**
- A free **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey) (optional for non-AI math tools)

### 1. Backend Setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create `backend/.env` from the template:
```powershell
Copy-Item .env.example .env
```
Open `backend/.env` and set your Gemini API key:
```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
BACKEND_HOST=127.0.0.1
BACKEND_PORT=8000
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```
> **Security Note**: Never commit `backend/.env` and never put API keys in `frontend/`.

Run the backend server:
```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### Quick Launch (Windows PowerShell)
From the project root:
```powershell
.\start-dev.ps1
```

---

## API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Backend, SymPy, and AI configuration readiness status |
| `POST` | `/api/chat` | Conversational Math, Logic & Reasoning chat |
| `POST` | `/api/solve` | Symbolic math, equations, calculus, matrices, stats |
| `POST` | `/api/calculate` | Safe scientific calculator expression evaluation |
| `POST` | `/api/explain` | Concept & formula explanations |
| `POST` | `/api/graph` | Safe multi-function sampling for Plotly |
| `POST` | `/api/image-question` | Multipart JPEG/PNG/WebP upload & vision solving |
| `POST` | `/api/practice` | Generate practice problems |
| `POST` | `/api/practice/check` | Verify user practice answers |
| `POST` | `/api/verify` | Independent verification of proposed answers |
| `POST` | `/api/reasoning/solve` | Systematic reasoning & MCQ option elimination |
| `POST` | `/api/reasoning/hint` | Progressive reasoning hints |
| `POST` | `/api/reasoning/truth-table` | Propositional logic truth table & entailment checker |
| `POST` | `/api/reasoning/sequence` | Number series pattern detection & ambiguity check |

---

## Testing

Run the backend unit & API integration tests:
```powershell
backend\venv\Scripts\python.exe -m pytest backend/tests/test_mathgenius.py -v
```

Build the frontend production bundle to verify compilation:
```powershell
cd frontend
npm run build
```

---

## Security & Privacy
- **No `eval()`**: User math expressions are parsed exclusively via SymPy `parse_expr` with restricted `SAFE_GLOBALS`, whitelisted functions, length/complexity bounds, and execution timeouts.
- **Key Isolation**: `GEMINI_API_KEY` stays strictly in the backend environment and is never returned by any endpoint.
- **Image Validation**: Uploads are verified for MIME type, size limit (5 MB), and Pillow image integrity.
- **CORS & Rate Limiting**: Configurable allowed origins and sliding-window per-IP rate limiting.

## Limitations & Future Roadmap
- **Local Chat Storage**: Conversations are stored in browser `localStorage` in v1 (clearing browser data removes history; no cross-device sync without adding a database).
- **Offline Mode**: Without `GEMINI_API_KEY`, AI-generated conceptual explanations, vision OCR, and open-ended verbal/critical reasoning require API configuration, while the Calculator, Symbolic Solver, Graphing, Truth Table Lab, Sequence Analyzer, and SymPy Practice Drills continue working offline.
- **Planned Enhancements**: Database persistence, user accounts, PDF export, voice input/explanations, multilingual support (including Kannada and Hindi), and interactive formula library.
