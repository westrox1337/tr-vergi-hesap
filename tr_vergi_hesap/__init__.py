"""Türkçe bordro ve vergi hesapları: brütten nete / netten brüte maaş, kıdem ve ihbar tazminatı,
KDV ve stopaj. Bağımlılık yok, para tutarları ``Decimal``.

Tüm oranlar ve tutarlar 2025-2026 için resmî kaynaklardan alınmıştır (bkz. ``veriler`` ve README).
Sonuçlar bilgilendirme amaçlıdır.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Iterable, Optional, Sequence, Union

from tr_vergi_hesap.veriler import (
    DAMGA_VERGISI_ORANI,
    ISSIZLIK_ISCI_ORANI,
    KDV_ORANLARI,
    SGK_ISCI_ORANI,
    STOPAJ_ORANLARI,
    Dilim,
    VeriYok,
    kidem_tavani,
    yil_verisi,
)

__all__ = [
    "brutten_nete", "yillik_bordro", "netten_brute", "gelir_vergisi",
    "kidem_tazminati", "ihbar_suresi_hafta", "ihbar_tazminati",
    "kdv_ekle", "kdv_ayir", "stopaj", "kidem_tavani",
    "Bordro", "KidemSonucu", "IhbarSonucu", "KdvSonucu", "StopajSonucu", "VeriYok",
    "AYLAR",
]
__version__ = "0.1.0"

AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")

Tutar = Union[Decimal, int, str]
KURUS = Decimal("0.01")


def kurus(x: Decimal) -> Decimal:
    """Kuruşa yuvarlar (yarım yukarı)."""
    return x.quantize(KURUS, rounding=ROUND_HALF_UP)


def _para(deger: Tutar, ad: str = "tutar") -> Decimal:
    """Sayıyı Decimal'e çevirir. Türkçe biçimli metin kabul edilir: "50.000,50". float kabul edilmez."""
    if isinstance(deger, float):
        raise TypeError(f"{ad} float olamaz; Decimal ya da metin kullan (ör. Decimal('50000.50'))")
    if isinstance(deger, str):
        s = deger.strip().replace(" ", "").replace("TL", "").replace("₺", "")
        if "," in s:
            s = s.replace(".", "").replace(",", ".")
        elif s.count(".") > 1 or (("." in s) and len(s.rsplit(".", 1)[1]) == 3):
            s = s.replace(".", "")
        try:
            d = Decimal(s)
        except InvalidOperation:
            raise ValueError(f"{ad} sayı değil: {deger!r}") from None
    elif isinstance(deger, (int, Decimal)):
        d = Decimal(deger)
    else:
        raise TypeError(f"{ad} sayı olmalı: {deger!r}")
    if not d.is_finite():
        raise ValueError(f"{ad} sonlu bir sayı olmalı")
    return d


def _pozitif(deger: Tutar, ad: str) -> Decimal:
    d = _para(deger, ad)
    if d < 0:
        raise ValueError(f"{ad} negatif olamaz")
    return d


def _ay_kontrol(ay: int) -> int:
    ay = int(ay)
    if not 1 <= ay <= 12:
        raise ValueError(f"ay 1-12 arasında olmalı: {ay}")
    return ay


# ---------------------------------------------------------------- gelir vergisi

def _dilim_vergileri(bas: Decimal, son: Decimal, tarife: Sequence[Dilim]) -> list[Decimal]:
    """(bas, son] aralığındaki matrahın her dilime düşen vergisini (yuvarlanmamış) döner."""
    parcalar: list[Decimal] = []
    alt = Decimal(0)
    for d in tarife:
        ust = d.ust if d.ust is not None else son
        s = max(bas, alt)
        e = min(son, ust)
        if e > s:
            parcalar.append((e - s) * d.oran)
        alt = ust
        if alt >= son:
            break
    return parcalar


def gelir_vergisi(matrah: Tutar, yil: int, onceki_kumulatif: Tutar = 0) -> Decimal:
    """Ücret tarifesine göre, kümülatif matrahı ``onceki_kumulatif`` olan bir ayın gelir vergisi.

    Matrah dilimlere bölünür, her dilimin vergisi ayrı ayrı kuruşa yuvarlanır (bordro yöntemi).
    """
    v = yil_verisi(yil)
    m = _pozitif(matrah, "matrah")
    once = _pozitif(onceki_kumulatif, "onceki_kumulatif")
    return sum((kurus(p) for p in _dilim_vergileri(once, once + m, v.ucret_tarifesi)), Decimal(0))


# ---------------------------------------------------------------- bordro

@dataclass(frozen=True)
class Bordro:
    yil: int
    ay: int
    brut: Decimal
    sgk_isci: Decimal
    issizlik_isci: Decimal
    gelir_vergisi_matrahi: Decimal
    kumulatif_matrah: Decimal            # bu ay dahil
    gelir_vergisi_hesaplanan: Decimal    # istisna öncesi
    gelir_vergisi_istisnasi: Decimal     # asgari ücret istisnası (GVK 23/18)
    gelir_vergisi: Decimal              # ödenecek
    damga_vergisi_hesaplanan: Decimal
    damga_vergisi_istisnasi: Decimal
    damga_vergisi: Decimal
    net: Decimal
    asgari_kumulatif_matrah: Decimal     # istisna için asgari ücretin kümülatif matrahı, bu ay dahil

    @property
    def ay_adi(self) -> str:
        return AYLAR[self.ay - 1]

    @property
    def kesintiler_toplami(self) -> Decimal:
        return self.brut - self.net


def _asgari_matrah(yil: int) -> Decimal:
    a = yil_verisi(yil).asgari_ucret_brut
    return a - kurus(a * SGK_ISCI_ORANI) - kurus(a * ISSIZLIK_ISCI_ORANI)


def brutten_nete(brut: Tutar, yil: int, ay: int = 1, *,
                 onceki_kumulatif: Tutar = 0,
                 asgari_onceki_kumulatif: Optional[Tutar] = None,
                 istisna: bool = True) -> Bordro:
    """Bir aylık brüt ücretten net ücreti hesaplar (4/a işçi, tam ay).

    ``onceki_kumulatif``: bu aydan önceki ayların gelir vergisi matrahları toplamı.
    ``asgari_onceki_kumulatif``: asgari ücret istisnası için asgari ücretin önceki aylardaki
    kümülatif matrahı. Verilmezse yıl başından beri çalışıldığı varsayılır: (ay - 1) x asgari matrah.
    Yıl içinde işe girenler için işe giriş ayından itibaren sayılmalıdır.
    """
    v = yil_verisi(yil)
    ay = _ay_kontrol(ay)
    b = _pozitif(brut, "brut")
    once = _pozitif(onceki_kumulatif, "onceki_kumulatif")
    a_matrah = _asgari_matrah(yil)
    if asgari_onceki_kumulatif is None:
        a_once = a_matrah * (ay - 1)
    else:
        a_once = _pozitif(asgari_onceki_kumulatif, "asgari_onceki_kumulatif")

    pek = min(b, v.sgk_tavan)
    sgk = kurus(pek * SGK_ISCI_ORANI)
    iss = kurus(pek * ISSIZLIK_ISCI_ORANI)
    matrah = b - sgk - iss

    gv = gelir_vergisi(matrah, yil, once)
    gv_ist = gelir_vergisi(a_matrah, yil, a_once) if istisna else Decimal("0.00")
    gv_ist = min(gv_ist, gv)
    gv_odenen = gv - gv_ist

    dv = kurus(b * DAMGA_VERGISI_ORANI)
    dv_ist = min(kurus(v.asgari_ucret_brut * DAMGA_VERGISI_ORANI), dv) if istisna else Decimal("0.00")
    dv_odenen = dv - dv_ist

    net = b - sgk - iss - gv_odenen - dv_odenen
    return Bordro(
        yil=int(yil), ay=ay, brut=b, sgk_isci=sgk, issizlik_isci=iss,
        gelir_vergisi_matrahi=matrah, kumulatif_matrah=once + matrah,
        gelir_vergisi_hesaplanan=gv, gelir_vergisi_istisnasi=gv_ist, gelir_vergisi=gv_odenen,
        damga_vergisi_hesaplanan=dv, damga_vergisi_istisnasi=dv_ist, damga_vergisi=dv_odenen,
        net=net, asgari_kumulatif_matrah=a_once + (a_matrah if istisna else 0),
    )


def yillik_bordro(brut: Union[Tutar, Iterable[Tutar]], yil: int, *,
                  baslangic_ayi: int = 1, bitis_ayi: int = 12,
                  onceki_kumulatif: Tutar = 0,
                  asgari_onceki_kumulatif: Optional[Tutar] = None,
                  istisna: bool = True) -> list[Bordro]:
    """Ay ay bordro. ``brut`` tek bir tutar (her ay aynı) ya da 12 aylık bir liste olabilir.

    ``baslangic_ayi``: yıl içinde işe giriş ayı. İstisnanın asgari ücret kümülatifi bu aydan başlar.
    """
    bas = _ay_kontrol(baslangic_ayi)
    bit = 12 if bitis_ayi is None else _ay_kontrol(bitis_ayi)
    if bit < bas:
        raise ValueError("bitis_ayi, baslangic_ayi'ndan küçük olamaz")
    if isinstance(brut, (list, tuple)):
        if len(brut) != 12:
            raise ValueError("brut listesi 12 aylık olmalı")
        brutler = list(brut)
    else:
        brutler = [brut] * 12
    a_matrah = _asgari_matrah(yil)
    a_once = None if asgari_onceki_kumulatif is None else _pozitif(asgari_onceki_kumulatif, "asgari_onceki_kumulatif")
    sonuc: list[Bordro] = []
    kum = _pozitif(onceki_kumulatif, "onceki_kumulatif")
    for ay in range(bas, bit + 1):
        a_k = a_matrah * (ay - bas) if a_once is None else a_once
        b = brutten_nete(brutler[ay - 1], yil, ay, onceki_kumulatif=kum,
                         asgari_onceki_kumulatif=a_k, istisna=istisna)
        sonuc.append(b)
        kum = b.kumulatif_matrah
        if a_once is not None and istisna:
            a_once = a_once + a_matrah
    return sonuc


def netten_brute(net: Tutar, yil: int, ay: int = 1, *,
                 onceki_kumulatif: Tutar = 0,
                 asgari_onceki_kumulatif: Optional[Tutar] = None,
                 istisna: bool = True) -> Bordro:
    """İstenen net ücreti veren brüt ücreti kuruş hassasiyetiyle bulur (ikili arama).

    Kuruş yuvarlamaları yüzünden bazı net tutarlar hiçbir brütle tam tutmaz; o durumda neti
    istenen tutardan küçük olmayan en küçük brüt seçilir.
    """
    hedef = _pozitif(net, "net")
    kw = {"onceki_kumulatif": onceki_kumulatif, "asgari_onceki_kumulatif": asgari_onceki_kumulatif,
              "istisna": istisna}
    alt = hedef
    ust = hedef * 3 + Decimal(1000)
    while brutten_nete(ust, yil, ay, **kw).net < hedef:
        ust *= 2
    # kuruş cinsinden ikili arama: net(b) >= hedef olan en küçük b
    alt_k = int(alt / KURUS)
    ust_k = int(ust / KURUS) + 1
    while alt_k < ust_k:
        orta = (alt_k + ust_k) // 2
        if brutten_nete(Decimal(orta) * KURUS, yil, ay, **kw).net >= hedef:
            ust_k = orta
        else:
            alt_k = orta + 1
    return brutten_nete(Decimal(alt_k) * KURUS, yil, ay, **kw)


# ---------------------------------------------------------------- kıdem / ihbar

def _sure(yil: int, ay: int, gun: int) -> tuple[int, int, int]:
    yil, ay, gun = int(yil), int(ay), int(gun)
    if min(yil, ay, gun) < 0:
        raise ValueError("çalışma süresi negatif olamaz")
    return yil, ay, gun


@dataclass(frozen=True)
class KidemSonucu:
    brut: Decimal
    damga_vergisi: Decimal
    net: Decimal
    esas_ucret: Decimal            # tavana takıldıysa tavan
    giydirilmis_brut_ucret: Decimal
    tavan: Decimal
    tavana_takildi: bool
    hizmet_suresi_yil: Decimal     # yıl cinsinden, kesirli


def kidem_tazminati(giydirilmis_brut_ucret: Tutar, yil: int, ay: int, *,
                    hizmet_yil: int = 0, hizmet_ay: int = 0, hizmet_gun: int = 0) -> KidemSonucu:
    """Kıdem tazminatı: her tam yıl için 30 günlük giydirilmiş brüt ücret; artan süreler oranlanır.

    ``yil``, ``ay``: iş sözleşmesinin sona erdiği yıl ve ay (o dönemin tavanı uygulanır).
    Kıdem tazminatından yalnızca damga vergisi kesilir (binde 7,59); gelir vergisi ve SGK primi kesilmez.
    """
    tavan = kidem_tavani(yil, ay)
    ucret = _pozitif(giydirilmis_brut_ucret, "giydirilmis_brut_ucret")
    hy, ha, hg = _sure(hizmet_yil, hizmet_ay, hizmet_gun)
    sure = Decimal(hy) + Decimal(ha) / 12 + Decimal(hg) / 365
    esas = min(ucret, tavan)
    brut = kurus(esas * sure)
    dv = kurus(brut * DAMGA_VERGISI_ORANI)
    return KidemSonucu(brut=brut, damga_vergisi=dv, net=brut - dv, esas_ucret=esas,
                       giydirilmis_brut_ucret=ucret, tavan=tavan, tavana_takildi=ucret > tavan,
                       hizmet_suresi_yil=sure)


def ihbar_suresi_hafta(hizmet_yil: int = 0, hizmet_ay: int = 0, hizmet_gun: int = 0) -> int:
    """4857 sayılı İş Kanunu 17. madde: 6 aydan az 2, 6 ay-1,5 yıl 4, 1,5-3 yıl 6, 3 yıldan fazla 8 hafta."""
    hy, ha, hg = _sure(hizmet_yil, hizmet_ay, hizmet_gun)
    ay = hy * 12 + ha
    # Sınırlar dahil: tam 6 ay -> 4 hafta; tam 1,5 yıl (18 ay) -> 4 hafta; tam 3 yıl (36 ay) -> 6 hafta.
    if ay < 6:
        return 2
    if ay < 18 or (ay == 18 and hg == 0):
        return 4
    if ay < 36 or (ay == 36 and hg == 0):
        return 6
    return 8


@dataclass(frozen=True)
class IhbarSonucu:
    brut: Decimal
    gelir_vergisi: Decimal
    damga_vergisi: Decimal
    net: Decimal
    ihbar_suresi_hafta: int
    ihbar_suresi_gun: int


def ihbar_tazminati(giydirilmis_brut_ucret: Tutar, yil: int, *,
                    hizmet_yil: int = 0, hizmet_ay: int = 0, hizmet_gun: int = 0,
                    onceki_kumulatif: Tutar = 0) -> IhbarSonucu:
    """İhbar tazminatı = günlük giydirilmiş brüt ücret x ihbar süresi (hafta x 7 gün). Günlük = aylık / 30.

    İhbar tazminatından gelir vergisi ve damga vergisi kesilir; SGK ve işsizlik primi kesilmez.
    Gelir vergisi, ``onceki_kumulatif`` (o yıl önceki ücret matrahları) üzerine ücret tarifesiyle hesaplanır.
    Asgari ücret istisnası uygulanmaz.
    """
    yil_verisi(yil)
    ucret = _pozitif(giydirilmis_brut_ucret, "giydirilmis_brut_ucret")
    hafta = ihbar_suresi_hafta(hizmet_yil, hizmet_ay, hizmet_gun)
    gun = hafta * 7
    brut = kurus(ucret * gun / 30)
    gv = gelir_vergisi(brut, yil, onceki_kumulatif)
    dv = kurus(brut * DAMGA_VERGISI_ORANI)
    return IhbarSonucu(brut=brut, gelir_vergisi=gv, damga_vergisi=dv, net=brut - gv - dv,
                       ihbar_suresi_hafta=hafta, ihbar_suresi_gun=gun)


# ---------------------------------------------------------------- KDV / stopaj

@dataclass(frozen=True)
class KdvSonucu:
    haric: Decimal
    kdv: Decimal
    dahil: Decimal
    oran: Decimal


def _kdv_orani(oran: Tutar) -> Decimal:
    o = _para(oran, "oran")
    if o not in KDV_ORANLARI:
        raise ValueError("KDV oranı 1, 10 ya da 20 olmalı")
    return o


def kdv_ekle(haric: Tutar, oran: Tutar = 20) -> KdvSonucu:
    """KDV hariç tutara KDV ekler."""
    h = _pozitif(haric, "haric")
    o = _kdv_orani(oran)
    k = kurus(h * o / 100)
    return KdvSonucu(haric=h, kdv=k, dahil=h + k, oran=o)


def kdv_ayir(dahil: Tutar, oran: Tutar = 20) -> KdvSonucu:
    """KDV dahil tutardan KDV'yi ayırır."""
    d = _pozitif(dahil, "dahil")
    o = _kdv_orani(oran)
    h = kurus(d / (1 + o / 100))
    return KdvSonucu(haric=h, kdv=d - h, dahil=d, oran=o)


@dataclass(frozen=True)
class StopajSonucu:
    brut: Decimal
    stopaj: Decimal
    net: Decimal
    oran: Decimal
    tur: str


def stopaj(tutar: Tutar, tur: str = "serbest_meslek", *, net_uzerinden: bool = False) -> StopajSonucu:
    """Stopaj (gelir vergisi kesintisi). ``tur``: serbest_meslek, telif, kira, kar_payi, yillara_sari_insaat.

    ``net_uzerinden=True`` ise verilen tutar ele geçen net kabul edilir ve brüt geriye hesaplanır
    (ör. net 10.000 TL anlaşılan kira -> brüt 12.500 TL).
    """
    if tur not in STOPAJ_ORANLARI:
        raise ValueError(f"bilinmeyen stopaj türü: {tur!r}. Seçenekler: {', '.join(STOPAJ_ORANLARI)}")
    oran = STOPAJ_ORANLARI[tur][0]
    t = _pozitif(tutar, "tutar")
    if net_uzerinden:
        brut = kurus(t / (1 - oran))
        s = brut - t
        return StopajSonucu(brut=brut, stopaj=s, net=t, oran=oran, tur=tur)
    s = kurus(t * oran)
    return StopajSonucu(brut=t, stopaj=s, net=t - s, oran=oran, tur=tur)
