"""2025 ve 2026 yılları için bordro ve vergi parametreleri.

Her değerin yanında kaynağı yazılıdır. Kaynağı doğrulanamayan bir değer buraya eklenmez;
olmayan bir yıl ya da dönem istenirse ``VeriYok`` hatası verilir.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal as D
from typing import Optional

RG_ASGARI_2026 = "https://www.resmigazete.gov.tr/eskiler/2025/12/20251226-6.pdf"
CSGB_BULTEN_2026 = ("https://www.csgb.gov.tr/yayinlar/calisma-hayati-istatistikleri-e-bulteni/"
                    "subat-2026/ucret-ve-sendikal-istatistikler.html")
GVT_329 = "https://resmigazete.gov.tr/eskiler/2024/12/20241230M2-12.htm"
GVT_332 = "https://www.memurlar.net/haber/1155986/2026-gelir-vergisi-dilimlerini-gosteren-teblig-r-g-de-yayimlandi.html"
SGK_PRIM = ("https://www.sgk.gov.tr/Content/Post/c7812ea8-5087-413f-aeb5-d3c1d153e11a/"
            "Isveren-Prim-Oranlari-2026-01-13-04-52-38")
SGK_PEK_2026 = ("https://www.lexpera.com.tr/mevzuat/genelgeler/prime-esas-kazanclar-alt-ve-ust-sinirlari-"
                "ile-bazi-islemlere-esas-tutarlar-konulu-07-01-2026-tarihli-1")
SGK_PEK_2025 = ("https://www.lexpera.com.tr/mevzuat/genelgeler/prime-esas-kazanclarin-alt-ve-ust-sinirlari-"
                "ile-bazi-islemlere-esas-tutarlara-iliskin-10-01-2025-1")
DAMGA = "https://cdn.gib.gov.tr/api/gibportal-file/file/getFile?objectKey=MEVZUAT_TEBLIGLER%2FUNIVERSAL%2F2025%2F488_Tablo1_01102025.pdf"
KIDEM_2025_1 = "https://www.ey.com/tr_tr/services/tax/sosyal-guvenlikte-gundem/sirkuler/2025/sirkuler-no-2"
KIDEM_2025_2 = "https://www.csgb.gov.tr/cgm/tr/duyurular/08072025/"
KIDEM_2026_1 = "https://www.memurlar.net/haber/1156448/2026-yili-mali-ve-sosyal-haklar-genelgesi-yayimlandi.html"
KIDEM_2026_2 = "https://www.alomaliye.com/2026/07/03/2026-ii-donem-kidem-tazminati-tavani-aciklandi/"
GVK_94 = ("https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey=arsiv%2Fyardim-kaynaklar%2F"
          "yararli-bilgiler%2Fgelir-vergisi-kanununun-94uncu-maddesinde-yer-alan-kesinti-oranlari.pdf")
KDV = "https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey=arsiv%2Fyardim-kaynaklar%2Fyararli-bilgiler%2Fkdv-oranlari.pdf"
IK_17 = "https://www.mevzuat.gov.tr/MevzuatMetin/1.5.4857.htm"


class VeriYok(ValueError):
    """İstenen yıl ya da dönem için doğrulanmış veri yok."""


@dataclass(frozen=True)
class Dilim:
    """Gelir vergisi dilimi: ``ust`` sınırına kadar (dahil) ``oran`` uygulanır; son dilimde ust=None."""
    ust: Optional[D]
    oran: D


@dataclass(frozen=True)
class Donem:
    """Yıl içinde bir tarih aralığı (ay olarak, iki uç dahil)."""
    bas_ay: int
    bit_ay: int
    tutar: D
    kaynak: str


@dataclass(frozen=True)
class YilVerisi:
    yil: int
    asgari_ucret_brut: D           # aylık brüt
    asgari_ucret_kaynak: str
    sgk_tavan: D                   # aylık prime esas kazanç üst sınırı
    sgk_tavan_kaynak: str
    ucret_tarifesi: tuple[Dilim, ...]   # ücret gelirleri tarifesi
    tarife_kaynak: str
    kidem_tavani: tuple[Donem, ...]


# İşçi payları (4/a, hizmet akdiyle çalışanlar): MYÖ %9 + GSS %5 = %14; işsizlik sigortası %1.
SGK_ISCI_ORANI = D("0.14")
ISSIZLIK_ISCI_ORANI = D("0.01")
# Ücret ödemelerinde damga vergisi: 488 sayılı Kanun (1) sayılı tablo IV/1-b, binde 7,59.
DAMGA_VERGISI_ORANI = D("0.00759")

YILLAR: dict[int, YilVerisi] = {
    2025: YilVerisi(
        yil=2025,
        asgari_ucret_brut=D("26005.50"),
        asgari_ucret_kaynak=CSGB_BULTEN_2026,
        sgk_tavan=D("195041.40"),
        sgk_tavan_kaynak=SGK_PEK_2025,
        ucret_tarifesi=(
            Dilim(D("158000"), D("0.15")),
            Dilim(D("330000"), D("0.20")),
            Dilim(D("1200000"), D("0.27")),
            Dilim(D("4300000"), D("0.35")),
            Dilim(None, D("0.40")),
        ),
        tarife_kaynak=GVT_329,
        kidem_tavani=(
            Donem(1, 6, D("46655.43"), KIDEM_2025_1),
            Donem(7, 12, D("53919.68"), KIDEM_2025_2),
        ),
    ),
    2026: YilVerisi(
        yil=2026,
        asgari_ucret_brut=D("33030.00"),
        asgari_ucret_kaynak=RG_ASGARI_2026,
        sgk_tavan=D("297270.00"),
        sgk_tavan_kaynak=SGK_PEK_2026,
        ucret_tarifesi=(
            Dilim(D("190000"), D("0.15")),
            Dilim(D("400000"), D("0.20")),
            Dilim(D("1500000"), D("0.27")),
            Dilim(D("5300000"), D("0.35")),
            Dilim(None, D("0.40")),
        ),
        tarife_kaynak=GVT_332,
        kidem_tavani=(
            Donem(1, 6, D("64948.77"), KIDEM_2026_1),
            Donem(7, 12, D("73729.87"), KIDEM_2026_2),
        ),
    ),
}

# KDV oranları (2025 ve 2026): (I) sayılı liste %1, (II) sayılı liste %10, diğerleri %20.
KDV_ORANLARI = (D("1"), D("10"), D("20"))

# Gelir Vergisi Kanunu 94. maddedeki yaygın stopaj (vergi kesintisi) oranları.
STOPAJ_ORANLARI: dict[str, tuple[D, str]] = {
    "serbest_meslek": (D("0.20"), "GVK 94/2-b: serbest meslek ödemeleri (noterlere yapılanlar hariç)"),
    "telif": (D("0.17"), "GVK 94/2-a: GVK 18 kapsamındaki serbest meslek (telif) işleri"),
    "kira": (D("0.20"), "GVK 94/5-a: GVK 70'teki mal ve hakların kiralanması (işyeri kirası vb.)"),
    "kar_payi": (D("0.15"), "GVK 94/6-b: tam mükellef kurumların dağıttığı kâr payları (22.12.2024'ten beri)"),
    "yillara_sari_insaat": (D("0.05"), "GVK 94/3: yıllara sari inşaat ve onarım işleri, diğer işler (1.4.2025'ten beri)"),
}

# 4857 sayılı İş Kanunu 17. madde ihbar süreleri: (kıdem üst sınırı ay olarak, hafta).
# 6 aydan az: 2 hafta; 6 ay - 1,5 yıl: 4 hafta; 1,5 - 3 yıl: 6 hafta; 3 yıldan fazla: 8 hafta.
IHBAR_SURELERI = ((6, 2), (18, 4), (36, 6), (None, 8))


def yil_verisi(yil: int) -> YilVerisi:
    try:
        return YILLAR[int(yil)]
    except (KeyError, ValueError):
        mevcut = ", ".join(str(y) for y in sorted(YILLAR))
        raise VeriYok(f"{yil} yılı için doğrulanmış veri yok. Mevcut yıllar: {mevcut}") from None


def kidem_tavani(yil: int, ay: int) -> D:
    v = yil_verisi(yil)
    for d in v.kidem_tavani:
        if d.bas_ay <= ay <= d.bit_ay:
            return d.tutar
    raise VeriYok(f"{yil}/{ay:02d} dönemi için kıdem tazminatı tavanı yok")
