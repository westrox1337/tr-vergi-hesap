"""Komut satırı: tr-vergi-hesap <komut> ...

  brut-net 50000 --yil 2026          yılın 12 ayı için bordro
  brut-net 50000 --yil 2026 --ay 3   tek ay (önceki aylar aynı brütle sayılır)
  net-brut 40000 --yil 2026 --ay 3
  kidem 50000 --yil 2026 --ay 8 --hizmet-yil 3 --hizmet-ay 6
  ihbar 50000 --yil 2026 --hizmet-yil 2
  kdv 1000 --oran 20 [--dahil]
  stopaj 10000 --tur kira [--net]
  parametreler --yil 2026
"""
from __future__ import annotations

import argparse
import sys
from typing import Optional
from decimal import Decimal

from tr_vergi_hesap import (
    _asgari_matrah,
    __version__, brutten_nete, ihbar_tazminati, kdv_ayir, kdv_ekle, kidem_tazminati,
    netten_brute, stopaj, yillik_bordro,
)
from tr_vergi_hesap.veriler import (
    DAMGA_VERGISI_ORANI, ISSIZLIK_ISCI_ORANI, KDV_ORANLARI, SGK_ISCI_ORANI, STOPAJ_ORANLARI,
    VeriYok, yil_verisi,
)


def tl(x: Decimal) -> str:
    """Decimal('40207.53') -> '40.207,53'."""
    s = f"{x:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _yuzde(o: Decimal) -> str:
    return ("%" + f"{o * 100:.2f}".rstrip("0").rstrip(".")).replace(".", ",")


def _bordro_yaz(b) -> None:
    print(f"{b.ay_adi} {b.yil}")
    print(f"  Brüt ücret                 {tl(b.brut):>14}")
    print(f"  SGK işçi payı (%14)        {tl(b.sgk_isci):>14}")
    print(f"  İşsizlik işçi payı (%1)    {tl(b.issizlik_isci):>14}")
    print(f"  Gelir vergisi matrahı      {tl(b.gelir_vergisi_matrahi):>14}")
    print(f"  Kümülatif matrah           {tl(b.kumulatif_matrah):>14}")
    print(f"  Hesaplanan gelir vergisi   {tl(b.gelir_vergisi_hesaplanan):>14}")
    print(f"  Asgari ücret GV istisnası  {tl(b.gelir_vergisi_istisnasi):>14}")
    print(f"  Ödenecek gelir vergisi     {tl(b.gelir_vergisi):>14}")
    print(f"  Ödenecek damga vergisi     {tl(b.damga_vergisi):>14}")
    print(f"  Net ücret                  {tl(b.net):>14}")


def _tablo_yaz(bordrolar) -> None:
    bas = ("Ay", "Brüt", "SGK işçi", "İşsizlik", "Küm. matrah", "GV istisna", "Gelir V.", "Damga V.", "Net")
    satirlar = [bas]
    for b in bordrolar:
        satirlar.append((b.ay_adi, tl(b.brut), tl(b.sgk_isci), tl(b.issizlik_isci), tl(b.kumulatif_matrah),
                         tl(b.gelir_vergisi_istisnasi), tl(b.gelir_vergisi), tl(b.damga_vergisi), tl(b.net)))
    gen = [max(len(s[i]) for s in satirlar) for i in range(len(bas))]
    for s in satirlar:
        print("  ".join(c.ljust(gen[i]) if i == 0 else c.rjust(gen[i]) for i, c in enumerate(s)))
    toplam_net = sum((b.net for b in bordrolar), Decimal(0))
    print(f"\nToplam net: {tl(toplam_net)} TL   Aylık ortalama net: {tl((toplam_net / len(bordrolar)).quantize(Decimal('0.01')))} TL")


def _kumulatif_coz(kumulatif) -> Optional[Decimal]:
    from tr_vergi_hesap import _para  # iç yardımcı
    return None if kumulatif is None else _para(kumulatif, "kumulatif")


def _bordro_ayi(brut, yil, ay, giris_ayi=1, kumulatif=None):
    """İstenen ayın bordrosu. Önceki aylar yıl başından (ya da işe giriş ayından) beri aynı brütle sayılır;
    --kumulatif verilirse önceki aylar yerine o kümülatif matrah kullanılır."""
    kum = _kumulatif_coz(kumulatif)
    ay = int(ay)
    if giris_ayi > ay:
        raise ValueError("--giris-ayi, --ay'dan büyük olamaz")
    a_once = _asgari_matrah(yil) * (ay - giris_ayi)
    if kum is None:
        return yillik_bordro(brut, yil, baslangic_ayi=giris_ayi, bitis_ayi=ay)[-1]
    return brutten_nete(brut, yil, ay, onceki_kumulatif=kum, asgari_onceki_kumulatif=a_once)


def _netten_brut_ayi(net, yil, ay, kumulatif=None):
    """İstenen ayda verilen neti veren brüt. Kümülatif verilmediyse yıl başından beri aynı brüt varsayılır."""
    kum = _kumulatif_coz(kumulatif)
    ay = int(ay)
    if kum is not None or ay == 1:
        return netten_brute(net, yil, ay, onceki_kumulatif=kum or 0)
    b = netten_brute(net, yil, ay)
    for _ in range(30):
        onceki = yillik_bordro(b.brut, yil, bitis_ayi=ay - 1)
        k = onceki[-1].kumulatif_matrah
        yeni = netten_brute(net, yil, ay, onceki_kumulatif=k)
        if yeni.brut == b.brut:
            return yeni
        b = yeni
    return b


def _binde(o: Decimal) -> str:
    return format(o * 1000, "f").rstrip("0").rstrip(".").replace(".", ",")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="tr-vergi-hesap",
                                description="Türkçe bordro ve vergi hesapları (2025-2026). Bilgilendirme amaçlıdır.")
    p.add_argument("--version", action="version", version=f"tr-vergi-hesap {__version__}")
    alt = p.add_subparsers(dest="komut", required=True)

    def yil_ay(sp, ay=True):
        sp.add_argument("--yil", type=int, required=True, help="2025 ya da 2026")
        if ay:
            sp.add_argument("--ay", type=int, default=None, help="1-12")

    s = alt.add_parser("brut-net", help="brüt ücretten net ücret")
    s.add_argument("brut")
    yil_ay(s)
    s.add_argument("--giris-ayi", type=int, default=1, help="yıl içindeki işe giriş ayı (istisna için)")
    s.add_argument("--kumulatif", default=None, help="önceki ayların gelir vergisi matrahı toplamı")

    s = alt.add_parser("net-brut", help="net ücretten brüt ücret")
    s.add_argument("net")
    yil_ay(s)
    s.add_argument("--kumulatif", default=None, help="önceki ayların gelir vergisi matrahı toplamı")

    s = alt.add_parser("kidem", help="kıdem tazminatı (tavan uygulanır)")
    s.add_argument("ucret", help="aylık giydirilmiş brüt ücret")
    yil_ay(s)
    s.add_argument("--hizmet-yil", type=int, default=0)
    s.add_argument("--hizmet-ay", type=int, default=0)
    s.add_argument("--hizmet-gun", type=int, default=0)

    s = alt.add_parser("ihbar", help="ihbar tazminatı")
    s.add_argument("ucret", help="aylık giydirilmiş brüt ücret")
    s.add_argument("--yil", type=int, required=True)
    s.add_argument("--hizmet-yil", type=int, default=0)
    s.add_argument("--hizmet-ay", type=int, default=0)
    s.add_argument("--hizmet-gun", type=int, default=0)
    s.add_argument("--kumulatif", default="0", help="o yıl önceki ücret gelir vergisi matrahı")

    s = alt.add_parser("kdv", help="KDV ekle ya da ayır")
    s.add_argument("tutar")
    s.add_argument("--oran", default="20", help="1, 10 ya da 20")
    s.add_argument("--dahil", action="store_true", help="tutar KDV dahil, KDV'yi ayır")

    s = alt.add_parser("stopaj", help="stopaj (vergi kesintisi)")
    s.add_argument("tutar")
    s.add_argument("--tur", default="serbest_meslek", choices=sorted(STOPAJ_ORANLARI))
    s.add_argument("--net", action="store_true", help="tutar net; brütü geriye hesapla")

    s = alt.add_parser("parametreler", help="yılın oran ve tutarlarını kaynaklarıyla listele")
    s.add_argument("--yil", type=int, required=True)

    a = p.parse_args(argv)
    try:
        return _calistir(a)
    except (ValueError, TypeError, VeriYok) as e:
        print(f"hata: {e}", file=sys.stderr)
        return 1


def _calistir(a) -> int:
    if a.komut == "brut-net":
        if a.ay is None:
            _tablo_yaz(yillik_bordro(a.brut, a.yil, baslangic_ayi=a.giris_ayi,
                                     onceki_kumulatif=_kumulatif_coz(a.kumulatif) or 0))
        else:
            _bordro_yaz(_bordro_ayi(a.brut, a.yil, a.ay, a.giris_ayi, a.kumulatif))
    elif a.komut == "net-brut":
        _bordro_yaz(_netten_brut_ayi(a.net, a.yil, a.ay or 1, a.kumulatif))
    elif a.komut == "kidem":
        k = kidem_tazminati(a.ucret, a.yil, a.ay or 1, hizmet_yil=a.hizmet_yil,
                            hizmet_ay=a.hizmet_ay, hizmet_gun=a.hizmet_gun)
        print(f"Kıdem tazminatı tavanı ({a.yil}/{a.ay or 1:02d})  {tl(k.tavan):>14}")
        print(f"Esas alınan aylık ücret          {tl(k.esas_ucret):>14}" + ("  (tavana takıldı)" if k.tavana_takildi else ""))
        print(f"Brüt kıdem tazminatı             {tl(k.brut):>14}")
        print(f"Damga vergisi (binde 7,59)       {tl(k.damga_vergisi):>14}")
        print(f"Net kıdem tazminatı              {tl(k.net):>14}")
    elif a.komut == "ihbar":
        i = ihbar_tazminati(a.ucret, a.yil, hizmet_yil=a.hizmet_yil, hizmet_ay=a.hizmet_ay,
                            hizmet_gun=a.hizmet_gun, onceki_kumulatif=a.kumulatif)
        print(f"İhbar süresi                     {i.ihbar_suresi_hafta} hafta ({i.ihbar_suresi_gun} gün)")
        print(f"Brüt ihbar tazminatı             {tl(i.brut):>14}")
        print(f"Gelir vergisi                    {tl(i.gelir_vergisi):>14}")
        print(f"Damga vergisi (binde 7,59)       {tl(i.damga_vergisi):>14}")
        print(f"Net ihbar tazminatı              {tl(i.net):>14}")
    elif a.komut == "kdv":
        k = kdv_ayir(a.tutar, a.oran) if a.dahil else kdv_ekle(a.tutar, a.oran)
        print(f"KDV hariç   {tl(k.haric):>14}")
        print(f"KDV (%{k.oran})  {tl(k.kdv):>14}")
        print(f"KDV dahil   {tl(k.dahil):>14}")
    elif a.komut == "stopaj":
        s = stopaj(a.tutar, a.tur, net_uzerinden=a.net)
        print(f"Brüt        {tl(s.brut):>14}")
        print(f"Stopaj ({_yuzde(s.oran)}) {tl(s.stopaj):>11}")
        print(f"Net         {tl(s.net):>14}")
    elif a.komut == "parametreler":
        v = yil_verisi(a.yil)
        print(f"{v.yil} parametreleri")
        print(f"  Aylık brüt asgari ücret     {tl(v.asgari_ucret_brut):>14}   {v.asgari_ucret_kaynak}")
        print(f"  SGK prime esas kazanç tavanı{tl(v.sgk_tavan):>14}   {v.sgk_tavan_kaynak}")
        print(f"  SGK işçi payı               {_yuzde(SGK_ISCI_ORANI):>14}")
        print(f"  İşsizlik sigortası işçi     {_yuzde(ISSIZLIK_ISCI_ORANI):>14}")
        print(f"  Damga vergisi (ücret)       binde {_binde(DAMGA_VERGISI_ORANI)}")
        print(f"  Ücret gelir vergisi tarifesi ({v.tarife_kaynak})")
        alt = Decimal(0)
        for d in v.ucret_tarifesi:
            if d.ust is None:
                print(f"    {tl(alt)} TL'den fazlası: {_yuzde(d.oran)}")
            else:
                print(f"    {tl(alt)} - {tl(d.ust)} TL: {_yuzde(d.oran)}")
                alt = d.ust
        for d in v.kidem_tavani:
            print(f"  Kıdem tazminatı tavanı {d.bas_ay:02d}-{d.bit_ay:02d}/{v.yil}  {tl(d.tutar):>12}   {d.kaynak}")
        print("  KDV oranları: " + ", ".join("%" + str(o) for o in KDV_ORANLARI))
        for tur, (o, aciklama) in STOPAJ_ORANLARI.items():
            print(f"  Stopaj {tur:<22} {_yuzde(o):>5}   {aciklama}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
