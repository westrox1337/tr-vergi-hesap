from decimal import Decimal as D

import pytest

from tr_vergi_hesap import (
    brutten_nete, gelir_vergisi, ihbar_suresi_hafta, ihbar_tazminati, kdv_ayir, kdv_ekle,
    kidem_tavani, kidem_tazminati, netten_brute, stopaj, yillik_bordro,
)
from tr_vergi_hesap.__main__ import main, tl
from tr_vergi_hesap.veriler import VeriYok, yil_verisi


# --- bilinen örneklerle çapraz kontrol -------------------------------------------------------

# hesapca.net "2026 Brüt-Net Maaş Tablosu": 50.000 TL brüt, 2026, ay ay net; yıllık toplam 466.135,63
HESAPCA_2026_50K = ["40207.53"] * 4 + ["39082.53", "38082.53", "38408.95", "39486.30", "39486.30",
                                       "37736.30", "36511.30", "36511.30"]


def test_2026_50k_hesapca_ile_ayni():
    b = yillik_bordro(50000, 2026)
    assert [str(x.net) for x in b] == HESAPCA_2026_50K
    assert sum(x.net for x in b) == D("466135.63")


def test_asgari_ucret_neti_resmi():
    # 2026: brüt 33.030,00 -> net 28.075,50 (ÇSGB); 2025: brüt 26.005,50 -> net 22.104,67
    assert all(x.net == D("28075.50") for x in yillik_bordro("33030", 2026))
    assert all(x.net == D("22104.67") for x in yillik_bordro("26005.50", 2025))


# KRM bordro parametreleri: asgari ücret gelir vergisi istisnası, ay ay
ISTISNA_2026 = ["4211.33"] * 6 + ["4537.75"] + ["5615.10"] * 5
ISTISNA_2025 = ["3315.70"] * 7 + ["4257.57"] + ["4420.93"] * 4


def test_asgari_ucret_istisnasi_tablosu():
    assert [str(x.gelir_vergisi_istisnasi) for x in yillik_bordro(100000, 2026)] == ISTISNA_2026
    assert [str(x.gelir_vergisi_istisnasi) for x in yillik_bordro(100000, 2025)] == ISTISNA_2025


def test_damga_vergisi_istisnasi():
    assert brutten_nete(100000, 2026).damga_vergisi_istisnasi == D("250.70")
    assert brutten_nete(100000, 2025).damga_vergisi_istisnasi == D("197.38")


def test_yil_icinde_ise_giris_istisnasi():
    # PratikBordro: Temmuz 2026'da işe girenin Aralık istisnası 4.211,33
    b = yillik_bordro(50000, 2026, baslangic_ayi=7)
    assert b[0].ay == 7 and len(b) == 6
    assert b[-1].gelir_vergisi_istisnasi == D("4211.33")


# --- gelir vergisi ---------------------------------------------------------------------------

def test_gelir_vergisi_dilimleri():
    # 2026 ücret tarifesi: 400.000 -> 28.500 + 210.000 x %20 = 70.500
    assert gelir_vergisi(400000, 2026) == D("70500.00")
    # 2025: 330.000 -> 23.700 + 172.000 x %20 = 58.100
    assert gelir_vergisi(330000, 2025) == D("58100.00")
    # kümülatif: önceki 180.000, bu ay 20.000 -> 10.000 x %15 + 10.000 x %20
    assert gelir_vergisi(20000, 2026, onceki_kumulatif=180000) == D("3500.00")


def test_sgk_tavani():
    b = brutten_nete(400000, 2026)
    assert b.sgk_isci == D("41617.80")      # 297.270 x %14
    assert b.issizlik_isci == D("2972.70")  # 297.270 x %1


# --- netten brüte ----------------------------------------------------------------------------

@pytest.mark.parametrize("yil", [2025, 2026])
@pytest.mark.parametrize("brut", ["33030", "40000", "50000", "75000", "120000", "350000"])
def test_netten_brute_geri_doner(yil, brut):
    for x in yillik_bordro(brut, yil):
        onceki = x.kumulatif_matrah - x.gelir_vergisi_matrahi
        geri = netten_brute(x.net, yil, x.ay, onceki_kumulatif=onceki)
        assert geri.net >= x.net
        assert geri.brut <= x.brut  # en küçük uygun brüt


# --- kıdem / ihbar ---------------------------------------------------------------------------

def test_kidem_tavani():
    assert kidem_tavani(2025, 6) == D("46655.43")
    assert kidem_tavani(2025, 7) == D("53919.68")
    assert kidem_tavani(2026, 6) == D("64948.77")
    assert kidem_tavani(2026, 7) == D("73729.87")


def test_kidem_hesabi():
    k = kidem_tazminati(50000, 2026, 3, hizmet_yil=3, hizmet_ay=6)
    assert k.brut == D("175000.00")            # 50.000 x 3,5
    assert k.damga_vergisi == D("1328.25")     # x binde 7,59
    assert k.net == D("173671.75")
    assert not k.tavana_takildi
    t = kidem_tazminati(80000, 2026, 8, hizmet_yil=2)
    assert t.tavana_takildi and t.esas_ucret == D("73729.87")
    assert t.brut == D("147459.74")


@pytest.mark.parametrize("sure,hafta", [
    ((0, 5, 29), 2), ((0, 6, 0), 4), ((1, 5, 0), 4), ((1, 6, 0), 4), ((1, 6, 1), 6),
    ((2, 0, 0), 6), ((3, 0, 0), 6), ((3, 0, 1), 8), ((10, 0, 0), 8),
])
def test_ihbar_sureleri(sure, hafta):
    assert ihbar_suresi_hafta(*sure) == hafta


def test_ihbar_hesabi():
    i = ihbar_tazminati(30000, 2026, hizmet_yil=2)
    assert i.ihbar_suresi_gun == 42
    assert i.brut == D("42000.00")
    assert i.gelir_vergisi == D("6300.00")
    assert i.damga_vergisi == D("318.78")
    assert i.net == i.brut - i.gelir_vergisi - i.damga_vergisi


# --- KDV / stopaj ----------------------------------------------------------------------------

def test_kdv():
    assert kdv_ekle(1000, 20).dahil == D("1200.00")
    assert kdv_ayir(1000, 10).haric == D("909.09")
    assert kdv_ayir("1.200,00", 20).kdv == D("200.00")
    with pytest.raises(ValueError):
        kdv_ekle(100, 18)


def test_stopaj():
    s = stopaj(10000, "kira")
    assert s.stopaj == D("2000.00") and s.net == D("8000.00")
    assert stopaj(10000, "kira", net_uzerinden=True).brut == D("12500.00")
    assert stopaj(10000, "telif").stopaj == D("1700.00")
    with pytest.raises(ValueError):
        stopaj(100, "yok")


# --- hatalar / girdi -------------------------------------------------------------------------

def test_olmayan_yil():
    with pytest.raises(VeriYok, match="2027"):
        brutten_nete(50000, 2027)
    with pytest.raises(VeriYok):
        yil_verisi(2024)


def test_float_kabul_edilmez():
    with pytest.raises(TypeError):
        brutten_nete(50000.0, 2026)


def test_turkce_bicim():
    assert brutten_nete("50.000", 2026).brut == D(50000)
    assert brutten_nete("50.000,50", 2026).brut == D("50000.50")


# --- komut satırı ----------------------------------------------------------------------------

def test_cli(capsys):
    assert main(["brut-net", "50000", "--yil", "2026"]) == 0
    assert "466.135,63" in capsys.readouterr().out
    assert main(["brut-net", "50000", "--yil", "2026", "--ay", "7"]) == 0
    assert "38.408,95" in capsys.readouterr().out
    assert main(["net-brut", "36.511,30", "--yil", "2026", "--ay", "12"]) == 0
    assert "50.000,00" in capsys.readouterr().out
    assert main(["parametreler", "--yil", "2025"]) == 0
    assert main(["kdv", "1000", "--oran", "10", "--dahil"]) == 0
    assert main(["stopaj", "10000", "--tur", "kira"]) == 0
    assert main(["kidem", "80000", "--yil", "2026", "--ay", "8", "--hizmet-yil", "2"]) == 0
    assert main(["ihbar", "30000", "--yil", "2026", "--hizmet-yil", "2"]) == 0
    assert main(["brut-net", "50000", "--yil", "2027"]) == 1
    assert "doğrulanmış veri yok" in capsys.readouterr().err


def test_tl_bicimi():
    assert tl(D("1234567.5")) == "1.234.567,50"
