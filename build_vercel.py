from pathlib import Path
from shutil import copytree

root = Path(__file__).resolve().parent
source = root / "static"
target = root / "public" / "static"

copytree(source, target, dirs_exist_ok=True)

files = [p for p in target.rglob("*") if p.is_file()]

print("Preparation Vercel : OK")
print(f"Fichiers statiques : {len(files)}")
