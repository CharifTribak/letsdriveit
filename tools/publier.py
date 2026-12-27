"""Prépare la version publiée dans _site/ : copie les fichiers du jeu et, dans la règle de sécurité (CSP) de chaque page,
remplace 'unsafe-inline' par l'empreinte exacte des scripts de la page. Un script injecté par un joueur malveillant
n'a pas cette empreinte : le navigateur refuse de l'exécuter.
Lancé par .github/workflows/pages.yml. Usage : python3 tools/publier.py"""
import base64, hashlib, re, shutil, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SITE = RACINE / "_site"
IGNORE = {".git", ".github", "tools", "_site", "README.md"}

shutil.rmtree(SITE, ignore_errors=True)
SITE.mkdir()
for f in RACINE.iterdir():
    if f.name not in IGNORE:
        (shutil.copytree if f.is_dir() else shutil.copy2)(f, SITE / f.name)

for page in SITE.rglob("*.html"):
    # newline="" : les fins de ligne comptent dans l'empreinte
    with open(page, encoding="utf-8", newline="") as h:
        s = h.read()
    m = re.search(r"script-src [^;\"]*'unsafe-inline'", s)
    if not m:
        continue
    codes = [c for a, c in re.findall(r"<script([^>]*)>(.*?)</script>", s, re.S) if "src=" not in a and c.strip()]
    if not codes:
        sys.exit(f"{page} : aucun script trouvé, règle non calculée")
    # le navigateur lit les fins de ligne CRLF comme LF
    h = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(c.replace("\r\n", "\n").encode()).digest()).decode() + "'" for c in codes)
    s = s.replace(m[0], m[0].replace("'unsafe-inline'", h), 1)
    with open(page, "w", encoding="utf-8", newline="") as f:
        f.write(s)
    print("OK", page.relative_to(SITE), len(codes), "scripts")
