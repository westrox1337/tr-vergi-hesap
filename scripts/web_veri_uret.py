"""docs/veriler.js'i tr_vergi_hesap/veriler.py'den üretir (web demosu aynı veri tablosunu kullansın diye).

    python scripts/web_veri_uret.py          # docs/veriler.js'i yazar
    python scripts/web_veri_uret.py --kontrol  # dosya güncel değilse 1 ile çıkar

Tutarlar kayıpsız olsun diye metin olarak yazılır.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

from tr_vergi_hesap import veriler as v  # noqa: E402

HEDEF = KOK / "docs" / "veriler.js"


def veri() -> dict:
    yillar = {}
    for yil, y in sorted(v.YILLAR.items()):
        yillar[str(yil)] = {
            "asgari_ucret_brut": str(y.asgari_ucret_brut), "asgari_ucret_kaynak": y.asgari_ucret_kaynak,
            "sgk_tavan": str(y.sgk_tavan), "sgk_tavan_kaynak": y.sgk_tavan_kaynak,
            "ucret_tarifesi": [[None if d.ust is None else str(d.ust), str(d.oran)] for d in y.ucret_tarifesi],
            "tarife_kaynak": y.tarife_kaynak,
            "kidem_tavani": [[d.bas_ay, d.bit_ay, str(d.tutar), d.kaynak] for d in y.kidem_tavani],
        }
    return {
        "yillar": yillar,
        "sgk_isci_orani": str(v.SGK_ISCI_ORANI),
        "issizlik_isci_orani": str(v.ISSIZLIK_ISCI_ORANI),
        "damga_vergisi_orani": str(v.DAMGA_VERGISI_ORANI),
        "damga_kaynak": v.DAMGA,
        "kdv_oranlari": [str(o) for o in v.KDV_ORANLARI],
        "stopaj_oranlari": {k: [str(o), a] for k, (o, a) in v.STOPAJ_ORANLARI.items()},
        "ihbar_sureleri": [list(x) for x in v.IHBAR_SURELERI],
    }


def metin() -> str:
    govde = json.dumps(veri(), ensure_ascii=False, indent=2)
    return (
        "// tr_vergi_hesap/veriler.py'den üretildi; elle değiştirmeyin: python scripts/web_veri_uret.py\n"
        "(function (kok) {\n  \"use strict\";\n"
        f"  const VERI = {govde.replace(chr(10), chr(10) + '  ')};\n"
        "  if (typeof module !== \"undefined\" && module.exports) module.exports = VERI; else kok.TrVergiVeri = VERI;\n"
        "})(this);\n"
    )


def main(argv: list[str]) -> int:
    if "--kontrol" in argv:
        return 0 if HEDEF.exists() and HEDEF.read_text(encoding="utf-8") == metin() else 1
    HEDEF.write_text(metin(), encoding="utf-8", newline="\n")
    print(f"{HEDEF} yazıldı")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
