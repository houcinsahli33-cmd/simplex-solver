import os

if os.environ.get("VERCEL") == "1":
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/simplex-matplotlib")

from app import create_app

app = create_app()
