"""Filtre de journal : remplace par *** toute valeur de secret (clés API, jetons) avant d'écrire un journal
dans le dépôt public. Usage : commande 2>&1 | python tests/masquer.py > journal.txt"""
import os
import re
import sys

NOMS = ["GEMINI_API_KEY", "CF_ACCOUNT_ID", "CF_API_TOKEN", "PEXELS_API_KEY", "PIXABAY_API_KEY", "YT_CLIENT_ID",
        "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "GITHUB_TOKEN"]
secrets = sorted({v for n in NOMS if len(v := os.environ.get(n, "")) >= 6}, key=len, reverse=True)
# par prudence, aussi tout paramètre d'URL qui ressemble à une clé
motif = re.compile(r"((?:key|token|access_token|refresh_token|client_secret)=)[^&\s\"']+", re.I)

for ligne in sys.stdin:
    for s in secrets:
        ligne = ligne.replace(s, "***")
    ligne = motif.sub(r"\1***", ligne)
    sys.stdout.write(ligne)
    sys.stdout.flush()
