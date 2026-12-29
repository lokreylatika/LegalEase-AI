import os
from pathlib import Path
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/".env")
def env(key,default=""):
    return os.getenv(key,default).strip()
DATA_DIR=Path(env("DATA_DIR",str(ROOT/"data"))).resolve()
MAX_UPLOAD=20_000_000
MAX_PAGES=100
MAX_TEXT=300_000
MAX_CONTEXT=22_000
DISCLAIMER="AI-generated legal information, not legal advice. Verify with a qualified legal professional."
