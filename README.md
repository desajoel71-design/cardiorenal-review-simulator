# 🫀🫘 Cardiorenal Review Simulator

An AI-powered journal peer-review simulator for medical narrative review manuscripts, focused on nephrology and cardiology.

## Features

- **7-Agent Review Pipeline**: Editorial desk screening, SANRA quality audit, three specialist reviewers (nephrology, cardiology, skeptic), citation verification, and a meta-editor final decision
- **PubMed Citation Verification**: Automatically checks every reference against PubMed and flags retractions
- **SANRA Scoring**: Structured quality assessment using the SANRA scale for narrative reviews
- **Downloadable Reports**: Export the complete multi-reviewer report as a Markdown file
- **Privacy-First**: Your API key is never stored on disk — entered per-session only

## Prerequisites

- Python 3.11 or higher
- A free **Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)

## Setup

1. **Clone or download** this project directory.

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**:
   ```bash
   streamlit run app.py
   ```

5. **In the sidebar**:
   - Paste your Gemini API key
   - Enter your email (required by NCBI/PubMed Entrez API)
   - Toggle individual review agents on/off
   - Click **Run Full Review**

## How to Get a Free Gemini API Key

1. Go to [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Sign in with your Google account
3. Click **Create API Key**
4. Copy the key and paste it into the app's sidebar

## Supported Input Formats

- **Paste text** directly into the text area (up to 100,000 characters)
- **Upload a file**: `.txt` or `.docx` formats supported

## Agent Pipeline

| # | Agent | Role | Temperature |
|---|-------|------|-------------|
| 1 | Editorial Desk | Desk screening for novelty, timeliness, utility | 0.3 |
| 2 | SANRA Auditor | SANRA scale quality scoring (0–12) | 0.2 |
| 3 | Reviewer A | Academic Nephrologist (KDIGO expertise) | 0.7 |
| 4 | Reviewer B | Academic Cardiologist (HF specialist) | 0.7 |
| 5 | Reviewer C | Skeptic / "Reviewer 2" | 0.9 |
| 6 | Citation Checker | PubMed verification + retraction detection | 0.1 |
| 7 | Meta-Editor | Final decision letter synthesizing all reviews | 0.4 |

## License

This project is provided as-is for educational and research purposes.
