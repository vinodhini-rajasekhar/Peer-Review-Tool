# PRS Peer Review System

An AI-powered peer review system for Plastic and Reconstructive Surgery (PRS) manuscripts, following strict PRS editorial standards and reviewer expectations.

---

## Run from GitHub (launch the website)

Clone the repo, then run the backend and frontend. You’ll get the website at **http://localhost:5173**.

```bash
# 1. Clone the repo
git clone https://github.com/vinodhini-rajasekhar/PEERReview.git
cd PEERReview

# 2. Backend (Terminal 1)
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Edit .env and add OPENAI_API_KEY=your_key
uvicorn app.main:app --reload

# 3. Frontend (Terminal 2, new terminal)
cd frontend
npm install
npm run dev
```

Then open **http://localhost:5173** in your browser. Upload a PDF and click “Generate Peer Review”.

---

## Get a shareable link (public URL)

To share the app with a **single public link** (no need for others to clone or run anything):

1. **Push this repo to your GitHub** (create a repo and push the code).
2. **Deploy to Render (free tier):**
   - Go to [render.com](https://render.com) and sign in with GitHub.
   - Click **New → Web Service**.
   - Connect your **PEERReview** GitHub repo.
   - Render will use the `render.yaml` in the repo. Add environment variables in the dashboard:
     - `PRODUCTION` = `1`
     - `OPENAI_API_KEY` = your OpenAI API key (mark as **Secret**).
   - Click **Create Web Service**. After the build, you’ll get a URL like `https://prs-peer-review.onrender.com`.

3. **Share that URL** — anyone can open it and use the app.

**One-click deploy:** After the repo is on GitHub, you can use:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/vinodhini-rajasekhar/PEERReview)

(Repo: [github.com/vinodhini-rajasekhar/PEERReview](https://github.com/vinodhini-rajasekhar/PEERReview))

---

## Features

- **PDF Upload & Processing**: Upload and process PDF manuscripts with automatic section extraction
- **Evidence-Anchored Reviews**: Every critique requires specific manuscript citations (sections, tables, figures)
- **Structured Output**: Reviews follow strict PRS format with all required sections
- **Validation Layer**: Automatic validation of evidence citations, actionability, and completeness
- **Quality Scoring**: Automated scoring of review quality across multiple dimensions
- **Interactive UI**: Colorful, modern web interface for easy review generation and display

## Architecture

### Backend (FastAPI)
- **PDF Processing**: Extracts text, sections, tables, and figures from PDFs
- **Evidence Retrieval**: FAISS-based vector search for evidence anchoring
- **LLM Integration**: OpenAI GPT-4 with structured JSON output
- **Validation**: Automatic validation of review requirements
- **Scoring**: Quality metrics calculation

### Frontend (React + Vite)
- **Modern UI**: Tailwind CSS with gradient designs
- **Interactive Components**: Collapsible sections, progress indicators
- **Real-time Feedback**: Upload status, generation progress
- **Review Display**: Formatted review with color-coded sections

## Setup

### Backend Setup

1. Navigate to backend directory:
```bash
cd backend
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

5. Run the backend:
```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Run the development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:5173`

## Usage

1. **Upload Manuscript**: Select a PDF file and upload it through the web interface
2. **Generate Review**: Click "Generate Peer Review" to create an AI-powered review
3. **View Results**: 
   - Check the quality score
   - Review validation results
   - Read the full structured review

## Review Structure

The system generates reviews following this strict structure:

1. **Summary of the Article**: Research question, study design, principal findings
2. **Major Strengths**: 2-3 specific strengths with evidence citations
3. **Major Concerns and Recommendations**: Issues with evidence, rationale, and actionable recommendations
4. **Minor Issues and Editorial Suggestions**: Clarity, formatting, redundancy issues
5. **Statistical Assessment**: Test appropriateness, confounders, missing data, significance vs relevance
6. **Interpretation and Conclusions Check**: Assessment of whether conclusions are justified
7. **Overall Recommendation**: Accept, Minor Revisions, Major Revisions, or Reject

## Validation Requirements

The system validates:
- **Evidence Anchoring**: Every major concern must cite specific manuscript elements
- **Actionability**: Each concern must have actionable recommendations
- **Interpretation Check**: Must assess if conclusions are justified
- **Structure Completeness**: All required sections must be present
- **Statistical Assessment**: Complete statistical evaluation required

## API Endpoints

- `POST /api/upload`: Upload a PDF manuscript
- `POST /api/review`: Generate a peer review
- `GET /api/manuscripts`: List all processed manuscripts
- `GET /api/manuscript/{id}`: Get manuscript details

## Requirements

- Python 3.9+
- Node.js 18+
- OpenAI API key
- 4GB+ RAM (for FAISS indexing)

## More ways to share

- **Same Wi‑Fi:** Run in production mode and share `http://YOUR_IP:8000` (see [DEPLOY_AND_SHARE.md](DEPLOY_AND_SHARE.md)).
- **Temporary public URL:** Use [ngrok](https://ngrok.com) with `ngrok http 8000` (see [DEPLOY_AND_SHARE.md](DEPLOY_AND_SHARE.md)).

## License

This project is for academic/research use in peer review processes.
