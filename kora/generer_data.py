#!/usr/bin/env python3
"""Génère data.js pour la version web à partir des contenus de kora.py."""
import json
from pathlib import Path

import kora

NOMS = ["BLOCS", "QUESTIONS", "MOTIVATION", "ROLES", "OUTILS_CONNUS", "TICS", "MARQUEURS_STAR", "CARTES",
        "VOCAB", "PHRASES", "MOTS_BLOCS", "OUTILS_JOURNAL", "QUESTIONS_POINT", "PROFIL_DEFAUT", "ALIAS"]
data = {n: getattr(kora, n) for n in NOMS}
sortie = Path(__file__).with_name("data.js")
sortie.write_text("// Généré par generer_data.py depuis kora.py. Ne pas modifier à la main.\n"
                  "const DATA = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
print(f"{sortie} écrit ({sortie.stat().st_size} octets)")
