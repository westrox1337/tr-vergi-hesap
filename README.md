# tr-vergi-hesap

Türkçe bordro ve vergi hesapları: **brütten nete / netten brüte maaş** (SGK işçi payı, işsizlik sigortası,
kümülatif gelir vergisi, damga vergisi, asgari ücret istisnası), **kıdem tazminatı** (tavanlı),
**ihbar tazminatı**, **KDV** ekleme/ayırma ve yaygın **stopaj** oranları. 2025 ve 2026.
Bağımlılık yok, sadece Python standart kütüphanesi; para tutarları `Decimal`.

**Tarayıcıda dene:** https://westrox1337.github.io/tr-vergi-hesap/

```python
from decimal import Decimal
from tr_vergi_hesap import brutten_nete, yillik_bordro, netten_brute, kidem_tazminati, ihbar_tazminati
from tr_vergi_hesap import kdv_ekle, kdv_ayir, stopaj

b = brutten_nete(50000, 2026, ay=7)     # Temmuz 2026, yıl başından beri aynı brüt varsayılır
b.net                               # Decimal('38408.95')
b.gelir_vergisi, b.gelir_vergisi_istisnasi   # (Decimal('3962.25'), Decimal('4537.75'))

[x.net for x in yillik_bordro(50000, 2026)]  # 12 ay: 40.207,53 ... 36.511,30

netten_brute("38.408,95", 2026, ay=7, onceki_kumulatif="255.000").brut   # Decimal('50000.00')
                                     # (önceki ayların kümülatif matrahı verilmezse 0 sayılır; komut satırı yıl başından beri hesaplar)

k = kidem_tazminati(80000, 2026, ay=8, hizmet_yil=2)   # Ağustos 2026 tavanı 73.729,87
k.brut, k.tavana_takildi            # (Decimal('147459.74'), True)

i = ihbar_tazminati(30000, 2026, hizmet_yil=2)         # 6 hafta = 42 gün
i.brut, i.net                       # (Decimal('42000.00'), Decimal('35381.22'))

kdv_ekle(1000, 20).dahil             # Decimal('1200.00')
kdv_ayir(1000, 10).haric            # Decimal('909.09')
stopaj(10000, "kira").stopaj        # Decimal('2000.00')
```

Türkçe biçimli metin de kabul edilir: `"50.000"`, `"50.000,50"`. `float` kabul edilmez (kuruş hatası olmasın diye).

## Nasıl hesaplanıyor

**Brütten nete (4/a işçi, tam ay)**

1. SGK işçi payı %14 + işsizlik sigortası işçi payı %1; prime esas kazanç SGK tavanıyla sınırlıdır.
2. Gelir vergisi matrahı = brüt − SGK − işsizlik. Vergi, yıl içindeki **kümülatif** matrah üzerinden
   ücret tarifesiyle hesaplanır; matrah dilimlere bölünür, her dilimin vergisi ayrı ayrı kuruşa yuvarlanır.
3. **Asgari ücret istisnası** (GVK 23/18, 319 seri no.lu GVK Genel Tebliği): asgari ücretin aylık
   matrahına (brüt asgari ücret − %14 − %1) düşen gelir vergisi, asgari ücretin kendi kümülatif
   matrahıyla hesaplanır ve çalışanın vergisinden düşülür; düşülen tutar çalışanın o ayki vergisini aşamaz.
4. Damga vergisi binde 7,59; brüt asgari ücrete isabet eden kısmı istisnadır.

Netten brüte, kuruş hassasiyetinde ikili aramayla bulunur. Kuruş yuvarlamaları yüzünden bazı net
tutarlar hiçbir brütle tam tutmaz; o durumda neti istenenden küçük olmayan en küçük brüt seçilir.

**Kıdem tazminatı:** her tam yıl için 30 günlük giydirilmiş brüt ücret; yıldan artan ay ve günler oranlanır
(ay/12, gün/365). Esas ücret, sözleşmenin sona erdiği ayda geçerli tavanı aşamaz. Yalnızca damga vergisi
(binde 7,59) kesilir.

**İhbar tazminatı:** 4857 sayılı İş Kanunu 17. maddeye göre 6 aydan az kıdemde 2, 6 ay–1,5 yılda 4,
1,5–3 yılda 6, 3 yıldan fazlada 8 hafta. Tutar = günlük giydirilmiş brüt ücret (aylık / 30) x gün.
Gelir vergisi (kümülatif matrah verilebilir) ve damga vergisi kesilir; SGK primi kesilmez.

## Parametreler ve kaynaklar

| Parametre | 2025 | 2026 | Kaynak |
| --- | --- | --- | --- |
| Aylık brüt asgari ücret | 26.005,50 | 33.030,00 | [ÇSGB e-bülten Şubat 2026](https://www.csgb.gov.tr/yayinlar/calisma-hayati-istatistikleri-e-bulteni/subat-2026/ucret-ve-sendikal-istatistikler.html), [RG 26.12.2025/33119](https://www.resmigazete.gov.tr/eskiler/2025/12/20251226-6.pdf) |
| Aylık net asgari ücret (kontrol) | 22.104,67 | 28.075,50 | aynı |
| SGK prime esas kazanç tavanı (aylık) | 195.041,40 | 297.270,00 | [SGK 2025/2 genelgesi](https://www.lexpera.com.tr/mevzuat/genelgeler/prime-esas-kazanclarin-alt-ve-ust-sinirlari-ile-bazi-islemlere-esas-tutarlara-iliskin-10-01-2025-1), [SGK 2026/1 genelgesi](https://www.lexpera.com.tr/mevzuat/genelgeler/prime-esas-kazanclar-alt-ve-ust-sinirlari-ile-bazi-islemlere-esas-tutarlar-konulu-07-01-2026-tarihli-1) |
| SGK işçi payı / işsizlik işçi payı | %14 / %1 | %14 / %1 | [SGK prim oranları](https://www.sgk.gov.tr/Content/Post/c7812ea8-5087-413f-aeb5-d3c1d153e11a/Isveren-Prim-Oranlari-2026-01-13-04-52-38) |
| Damga vergisi (ücret) | binde 7,59 | binde 7,59 | [488 sayılı Kanun (1) sayılı tablo IV/1-b](https://cdn.gib.gov.tr/api/gibportal-file/file/getFile?objectKey=MEVZUAT_TEBLIGLER%2FUNIVERSAL%2F2025%2F488_Tablo1_01102025.pdf) |
| Kıdem tazminatı tavanı, Ocak–Haziran | 46.655,43 | 64.948,77 | [HMB genelgesi (EY sirküleri)](https://www.ey.com/tr_tr/services/tax/sosyal-guvenlikte-gundem/sirkuler/2025/sirkuler-no-2), [HMB genelgesi 06.01.2026](https://www.memurlar.net/haber/1156448/2026-yili-mali-ve-sosyal-haklar-genelgesi-yayimlandi.html) |
| Kıdem tazminatı tavanı, Temmuz–Aralık | 53.919,68 | 73.729,87 | [ÇSGB duyurusu 08.07.2025](https://www.csgb.gov.tr/cgm/tr/duyurular/08072025/), [HMB genelgesi 02.07.2026](https://www.alomaliye.com/2026/07/03/2026-ii-donem-kidem-tazminati-tavani-aciklandi/) |
| KDV oranları | %1, %10, %20 | %1, %10, %20 | [GİB KDV oranları](https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey=arsiv%2Fyardim-kaynaklar%2Fyararli-bilgiler%2Fkdv-oranlari.pdf) |

**Ücret gelirleri gelir vergisi tarifesi**

| 2025 ([GVK GT 329](https://resmigazete.gov.tr/eskiler/2024/12/20241230M2-12.htm)) | 2026 ([GVK GT 332](https://www.memurlar.net/haber/1155986/2026-gelir-vergisi-dilimlerini-gosteren-teblig-r-g-de-yayimlandi.html)) | Oran |
| --- | --- | --- |
| 158.000 TL'ye kadar | 190.000 TL'ye kadar | %15 |
| 330.000 TL'ye kadar | 400.000 TL'ye kadar | %20 |
| 1.200.000 TL'ye kadar | 1.500.000 TL'ye kadar | %27 |
| 4.300.000 TL'ye kadar | 5.300.000 TL'ye kadar | %35 |
| fazlası | fazlası | %40 |

**Stopaj oranları** ([GİB, GVK 94 kesinti oranları](https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey=arsiv%2Fyardim-kaynaklar%2Fyararli-bilgiler%2Fgelir-vergisi-kanununun-94uncu-maddesinde-yer-alan-kesinti-oranlari.pdf))

| Tür | Oran | Dayanak |
| --- | --- | --- |
| `serbest_meslek` | %20 | GVK 94/2-b |
| `telif` | %17 | GVK 94/2-a (GVK 18 kapsamı) |
| `kira` | %20 | GVK 94/5-a (işyeri kirası vb.) |
| `kar_payi` | %15 | GVK 94/6-b (22.12.2024'ten beri) |
| `yillara_sari_insaat` | %5 | GVK 94/3, diğer işler (1.4.2025'ten beri) |

**Çapraz kontrol:** 2026'da 50.000 TL brüt için ay ay net ücretler (Ocak–Nisan 40.207,53; Mayıs 39.082,53;
Haziran 38.082,53; Temmuz 38.408,95; Ağustos–Eylül 39.486,30; Ekim 37.736,30; Kasım–Aralık 36.511,30;
yıllık toplam 466.135,63) [hesapca.net tablosuyla](https://hesapca.net/brut-net-maas-tablosu/) birebir aynı.
Asgari ücretin neti iki yılda da resmî tutarı veriyor; asgari ücret gelir vergisi istisnası ay ay
[KRM bordro parametreleriyle](https://www.krm.com.tr/tr/bordro-parametreleri/) aynı.

## Kapsam dışı

- İşveren payları ve işveren maliyeti, teşvikler, emekli (SGDP) çalışanlar.
- Engellilik indirimi, BES, sendika aidatı, özel sağlık sigortası indirimi, yemek/yol yardımı istisnaları,
  fazla mesai, eksik gün.
- Birden fazla işverenden ücret, yıllık beyanname.
- Kıdem tazminatında tavanı aşan kısım için ayrıca gelir vergisi hesabı.

## Komut satırı

```
pip install .
tr-vergi-hesap brut-net 50000 --yil 2026            # 12 aylık tablo
tr-vergi-hesap brut-net 50000 --yil 2026 --ay 7      # tek ay
tr-vergi-hesap brut-net 50000 --yil 2026 --giris-ayi 7   # Temmuz'da işe giren
tr-vergi-hesap net-brut 36.511,30 --yil 2026 --ay 12
tr-vergi-hesap kidem 80000 --yil 2026 --ay 8 --hizmet-yil 2
tr-vergi-hesap ihbar 30000 --yil 2026 --hizmet-yil 2
tr-vergi-hesap kdv 1000 --oran 10 --dahil
tr-vergi-hesap stopaj 10000 --tur kira --net
tr-vergi-hesap parametreler --yil 2026
```

Verisi olmayan bir yıl istenirse (ör. 2027) program yanlış sonuç vermek yerine hata verir.

## Test

```
pip install pytest
python -m pytest
```

## Sorumluluk reddi

Bu kütüphane yalnızca **bilgilendirme amaçlıdır**; mali müşavirlik, hukuki ya da vergisel danışmanlık
yerine geçmez. Oranlar ve tutarlar yukarıdaki kaynaklardan alınmıştır ama sonradan değişebilir.
Kesin hesap için bordronuza ve ilgili kurumlara başvurun.

Lisans: MIT
