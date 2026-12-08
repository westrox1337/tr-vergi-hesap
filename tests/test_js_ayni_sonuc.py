"""docs/tr-vergi-hesap.js (web demosu) Python sürümüyle aynı sonucu vermeli; docs/veriler.js veriler.py'den üretilmiş olmalı."""
import json
import random
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

import tr_vergi_hesap as tv
from tr_vergi_hesap.__main__ import _netten_brut_ayi
from tr_vergi_hesap.veriler import VeriYok

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "docs" / "tr-vergi-hesap.js"

KOPRU = """
const T = require(process.argv[1]);
const g = JSON.parse(require("fs").readFileSync(0, "utf8"));
const KW = { onceki_kumulatif: "oncekiKumulatif", asgari_onceki_kumulatif: "asgariOncekiKumulatif", istisna: "istisna",
  baslangic_ayi: "baslangicAyi", bitis_ayi: "bitisAyi", hizmet_yil: "hizmetYil", hizmet_ay: "hizmetAy",
  hizmet_gun: "hizmetGun", net_uzerinden: "netUzerinden" };
const opt = (kw) => Object.fromEntries(Object.entries(kw).map(([k, v]) => [KW[k], v]));
const BORDRO = ["yil", "ay", "brut", "sgkIsci", "issizlikIsci", "gelirVergisiMatrahi", "kumulatifMatrah", "gelirVergisiHesaplanan",
  "gelirVergisiIstisnasi", "gelirVergisi", "damgaVergisiHesaplanan", "damgaVergisiIstisnasi", "damgaVergisi", "net",
  "asgariKumulatifMatrah", "kesintilerToplami"];
const alan = (o, adlar) => adlar.map((a) => String(o[a]));
const F = {
  brutten_nete: (a, kw) => alan(T.bruttenNete(a[0], a[1], a[2], opt(kw)), BORDRO),
  yillik_bordro: (a, kw) => T.yillikBordro(a[0], a[1], opt(kw)).map((b) => alan(b, BORDRO)),
  netten_brute: (a, kw) => alan(T.nettenBrute(a[0], a[1], a[2], opt(kw)), BORDRO),
  netten_brut_ayi: (a) => alan(T.nettenBruteAy(a[0], a[1], a[2], a[3]), BORDRO),
  gelir_vergisi: (a) => [String(T.gelirVergisi(a[0], a[1], a[2]))],
  kidem: (a, kw) => alan(T.kidemTazminati(a[0], a[1], a[2], opt(kw)), ["brut", "damgaVergisi", "net", "esasUcret", "giydirilmisBrutUcret", "tavan", "tavanaTakildi", "hizmetSuresiYil"]),
  ihbar_suresi: (a) => [String(T.ihbarSuresiHafta(a[0], a[1], a[2]))],
  ihbar: (a, kw) => alan(T.ihbarTazminati(a[0], a[1], opt(kw)), ["brut", "gelirVergisi", "damgaVergisi", "net", "ihbarSuresiHafta", "ihbarSuresiGun"]),
  kdv_ekle: (a) => alan(T.kdvEkle(a[0], a[1]), ["haric", "kdv", "dahil", "oran"]),
  kdv_ayir: (a) => alan(T.kdvAyir(a[0], a[1]), ["haric", "kdv", "dahil", "oran"]),
  stopaj: (a, kw) => alan(T.stopaj(a[0], a[1], opt(kw)), ["brut", "stopaj", "net", "oran", "tur"]),
  kidem_tavani: (a) => [String(T.kidemTavani(a[0], a[1]))],
  tl: (a) => [T.tl(T.D(a[0]))],
};
const cikti = g.map(([ad, args, kw]) => {
  try { return F[ad](args, kw || {}); }
  catch (e) { return { hata: e.tur || "JS:" + e.message }; }
});
process.stdout.write(JSON.stringify(cikti));
"""

BORDRO = ["yil", "ay", "brut", "sgk_isci", "issizlik_isci", "gelir_vergisi_matrahi", "kumulatif_matrah",
          "gelir_vergisi_hesaplanan", "gelir_vergisi_istisnasi", "gelir_vergisi", "damga_vergisi_hesaplanan",
          "damga_vergisi_istisnasi", "damga_vergisi", "net", "asgari_kumulatif_matrah", "kesintiler_toplami"]


def _alan(o, adlar):
    return [str(getattr(o, a)) for a in adlar]


def _tl(x):
    return tv.__main__.tl(x) if hasattr(tv, "__main__") else None


def _py(ad, a, kw):
    kw = dict(kw)
    if ad == "brutten_nete":
        return _alan(tv.brutten_nete(a[0], a[1], a[2], **kw), BORDRO)
    if ad == "yillik_bordro":
        return [_alan(b, BORDRO) for b in tv.yillik_bordro(a[0], a[1], **kw)]
    if ad == "netten_brute":
        return _alan(tv.netten_brute(a[0], a[1], a[2], **kw), BORDRO)
    if ad == "netten_brut_ayi":
        return _alan(_netten_brut_ayi(a[0], a[1], a[2], a[3]), BORDRO)
    if ad == "gelir_vergisi":
        return [str(tv.gelir_vergisi(a[0], a[1], a[2]))]
    if ad == "kidem":
        k = tv.kidem_tazminati(a[0], a[1], a[2], **kw)
        return [str(k.brut), str(k.damga_vergisi), str(k.net), str(k.esas_ucret), str(k.giydirilmis_brut_ucret),
                str(k.tavan), str(k.tavana_takildi).lower(), str(k.hizmet_suresi_yil)]
    if ad == "ihbar_suresi":
        return [str(tv.ihbar_suresi_hafta(*a))]
    if ad == "ihbar":
        i = tv.ihbar_tazminati(a[0], a[1], **kw)
        return [str(i.brut), str(i.gelir_vergisi), str(i.damga_vergisi), str(i.net), str(i.ihbar_suresi_hafta),
                str(i.ihbar_suresi_gun)]
    if ad in ("kdv_ekle", "kdv_ayir"):
        k = getattr(tv, ad)(a[0], a[1])
        return [str(k.haric), str(k.kdv), str(k.dahil), str(k.oran)]
    if ad == "stopaj":
        s = tv.stopaj(a[0], a[1], **kw)
        return [str(s.brut), str(s.stopaj), str(s.net), str(s.oran), s.tur]
    if ad == "kidem_tavani":
        return [str(tv.kidem_tavani(a[0], a[1]))]
    if ad == "tl":
        from tr_vergi_hesap.__main__ import tl
        return [tl(Decimal(a[0]))]
    raise KeyError(ad)


def _hata(ad, a, kw):
    try:
        return _py(ad, a, kw)
    except VeriYok:
        return {"hata": "VeriYok"}
    except TypeError:
        return {"hata": "TypeError"}
    except ValueError:
        return {"hata": "ValueError"}


def _tutar(r):
    k = r.random()
    if k < 0.30:
        return r.randint(0, 400000)
    if k < 0.50:
        return f"{r.randint(0, 400000)}.{r.randint(0, 99):02d}"
    if k < 0.65:
        s = f"{r.randint(1, 999)}.{r.randint(0, 999):03d},{r.randint(0, 99):02d}"
        return s if r.random() < 0.7 else s + " TL"
    if k < 0.72:
        return f"{r.randint(1, 999)}.{r.randint(0, 999):03d}"
    if k < 0.76:
        return r.choice([33030, "33030", "26005.50", "297270", "297270.01", "195041.40", 0, "0", "0,5", "1234.567", "1.234.567,891"])
    if k < 0.80:
        return r.choice(["abc", "", "-5", "1,2,3", " ", "1e3", 1.5, None, "₺ 1.000,00"])
    return f"{r.randint(1, 2000000)}.{r.randint(0, 999):03d}"


def _yil(r):
    return r.choice([2025, 2026, 2026, 2025, 2026, 2025, 2026, 2025, "2026", 2024, 2027, "x"][:11] if r.random() < 0.93 else [2024, 2027, "x"])


def _opsiyon(r):
    kw = {}
    if r.random() < 0.25:
        kw["onceki_kumulatif"] = _tutar(r)
    if r.random() < 0.15:
        kw["asgari_onceki_kumulatif"] = _tutar(r)
    if r.random() < 0.2:
        kw["istisna"] = r.random() < 0.5
    return kw


def _ay(r):
    return r.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 6, 7, 12] if r.random() < 0.95 else [0, 13, "5"])


def _durumlar():
    r = random.Random(2026)
    d = []
    for _ in range(260):
        d.append(["brutten_nete", [_tutar(r), _yil(r), _ay(r)], _opsiyon(r)])
    for _ in range(90):
        kw = _opsiyon(r)
        if r.random() < 0.4:
            kw["baslangic_ayi"] = r.randint(1, 12)
        if r.random() < 0.3:
            kw["bitis_ayi"] = r.randint(1, 12)
        brut = _tutar(r)
        if r.random() < 0.15:
            brut = [_tutar(r) if r.random() < 0.1 else r.randint(20000, 300000) for _ in range(r.choice([12, 12, 11]))]
        d.append(["yillik_bordro", [brut, _yil(r)], kw])
    for _ in range(70):
        d.append(["netten_brute", [r.choice([r.randint(10000, 200000), f"{r.randint(10000, 90000)}.{r.randint(0, 99):02d}", _tutar(r)]),
                                   r.choice([2025, 2026]), r.choice([1, 3, 7, 12])], _opsiyon(r)])
    for _ in range(25):
        d.append(["netten_brut_ayi", [r.choice([r.randint(20000, 150000), f"{r.randint(20000, 90000)}.{r.randint(0, 99):02d}"]),
                                       r.choice([2025, 2026]), r.choice([1, 2, 5, 9, 12]),
                                       r.choice([None, None, None, r.randint(0, 900000)])], {}])
    for _ in range(120):
        d.append(["gelir_vergisi", [_tutar(r), _yil(r), r.choice([0, 0, _tutar(r)])], {}])
    for _ in range(150):
        kw = {}
        for k in ("hizmet_yil", "hizmet_ay", "hizmet_gun"):
            if r.random() < 0.8:
                kw[k] = r.choice([0, 1, 2, 3, 5, 12, 20, 31, 364, -1, "2", "x"])
        d.append(["kidem", [r.choice([_tutar(r), r.randint(20000, 150000)]), _yil(r), _ay(r)], kw])
    for _ in range(120):
        d.append(["ihbar_suresi", [r.choice([0, 1, 2, 3, 5, 6, 12, 18, 30, 31, 36, -1]) for _ in range(3)], {}])
    for hy, ha, hg in [(0, 6, 0), (0, 5, 30), (1, 6, 0), (1, 6, 1), (3, 0, 0), (3, 0, 1), (0, 36, 0), (0, 0, 0)]:
        d.append(["ihbar_suresi", [hy, ha, hg], {}])
    for _ in range(100):
        kw = {k: r.choice([0, 1, 2, 4, 6, 40]) for k in ("hizmet_yil", "hizmet_ay", "hizmet_gun") if r.random() < 0.7}
        if r.random() < 0.3:
            kw["onceki_kumulatif"] = _tutar(r)
        d.append(["ihbar", [r.choice([_tutar(r), r.randint(20000, 150000)]), _yil(r)], kw])
    for _ in range(120):
        d.append([r.choice(["kdv_ekle", "kdv_ayir"]), [_tutar(r), r.choice([1, 10, 20, "20", "10,0", 8, 18, "x", 20.5])], {}])
    for _ in range(120):
        d.append(["stopaj", [_tutar(r), r.choice(["serbest_meslek", "telif", "kira", "kar_payi", "yillara_sari_insaat", "yok"])],
                  {"net_uzerinden": r.random() < 0.5}])
    for y in (2024, 2025, 2026, 2027):
        for a in (0, 1, 6, 7, 12, 13):
            d.append(["kidem_tavani", [y, a], {}])
    for x in ("0", "1", "1234.5", "1234567.891", "0.005", "0.015", "2.675", "40207.53", "12345678901.50"):
        d.append(["tl", [x], {}])
    return d


@pytest.mark.skipif(shutil.which("node") is None, reason="node kurulu değil")
def test_js_python_ile_ayni():
    durumlar = _durumlar()
    cikti = subprocess.run(["node", "-e", KOPRU, str(JS)], input=json.dumps(durumlar), capture_output=True,
                           text=True, encoding="utf-8", check=True).stdout
    js = json.loads(cikti)
    assert len(js) == len(durumlar)
    hatali = hatasiz = 0
    for (ad, a, kw), j in zip(durumlar, js):
        py = _hata(ad, a, kw)
        assert py == j, (ad, a, kw, py, j)
        if isinstance(py, dict):
            hatali += 1
        else:
            hatasiz += 1
    assert hatasiz > 800 and hatali > 60, (hatasiz, hatali)


def test_web_verisi_veriler_py_ile_ayni():
    # docs/veriler.js, veriler.py'den üretilir: değişiklik yapıldıysa `python scripts/web_veri_uret.py` çalıştırın.
    sonuc = subprocess.run([sys.executable, str(KOK / "scripts" / "web_veri_uret.py"), "--kontrol"])
    assert sonuc.returncode == 0, "docs/veriler.js güncel değil: python scripts/web_veri_uret.py"
