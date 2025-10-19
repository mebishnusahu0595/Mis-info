```md
# ML setup notes for Misinformation Detector

This file explains how to install heavy ML dependencies used for embeddings, classification and NLI.

1) Use Python 3.11 and a fresh venv

```bash
python3.11 -m venv venv-ml
source venv-ml/bin/activate
pip install -U pip setuptools wheel
```

2) Install system packages (Ubuntu/Debian example)

```bash
sudo apt update
sudo apt install -y build-essential libpq-dev cmake pkg-config git
# Install Rust for tokenizers if pip builds require it
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

3) Install Python ML dependencies

```bash
pip install -r requirements-ml.txt
```

4) Verify

In Python:
```py
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')
emb = model.encode(['test']).tolist()
print(len(emb[0]))
```

Notes:
- If you face tokenizers build issues, ensure Rust toolchain is installed and up-to-date.
- For GPU/CUDA, install the correct torch wheel from PyTorch website.

```
