import os
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(Path(__file__).resolve().parents[2] / '.env')

def setting(name: str, default: str = '') -> str:
    return os.getenv(name, default).strip()
