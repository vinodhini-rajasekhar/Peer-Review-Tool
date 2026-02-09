# Backend setup (Python 3.13)

Your `requirements.txt` is updated to work with **Python 3.13** (numpy and related packages use compatible versions).

## Install (clean)

In the backend folder with venv activated:

```bash
cd /Users/vinodhinirajasekar/Downloads/PEERReview/backend
source venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

Then start the server:

```bash
uvicorn app.main:app --reload
```

---

## If install still fails (e.g. pydantic-core)

Use **Python 3.11** or **3.12** instead of 3.13:

```bash
cd /Users/vinodhinirajasekar/Downloads/PEERReview/backend
deactivate
rm -rf venv
# Use 3.11 if you have it (e.g. from Homebrew or conda)
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
uvicorn app.main:app --reload
```

If `python3.11` is not found, install it:

```bash
brew install python@3.11
# Then use: /opt/homebrew/opt/python@3.11/bin/python3.11 -m venv venv
```

Or with **conda** (you have base):

```bash
conda create -n prs python=3.11 -y
conda activate prs
cd /Users/vinodhinirajasekar/Downloads/PEERReview/backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```
