// tr_vergi_hesap/veriler.py'den üretildi; elle değiştirmeyin: python scripts/web_veri_uret.py
(function (kok) {
  "use strict";
  const VERI = {
    "yillar": {
      "2025": {
        "asgari_ucret_brut": "26005.50",
        "asgari_ucret_kaynak": "https://www.csgb.gov.tr/yayinlar/calisma-hayati-istatistikleri-e-bulteni/subat-2026/ucret-ve-sendikal-istatistikler.html",
        "sgk_tavan": "195041.40",
        "sgk_tavan_kaynak": "https://www.lexpera.com.tr/mevzuat/genelgeler/prime-esas-kazanclarin-alt-ve-ust-sinirlari-ile-bazi-islemlere-esas-tutarlara-iliskin-10-01-2025-1",
        "ucret_tarifesi": [
          [
            "158000",
            "0.15"
          ],
          [
            "330000",
            "0.20"
          ],
          [
            "1200000",
            "0.27"
          ],
          [
            "4300000",
            "0.35"
          ],
          [
            null,
            "0.40"
          ]
        ],
        "tarife_kaynak": "https://resmigazete.gov.tr/eskiler/2024/12/20241230M2-12.htm",
        "kidem_tavani": [
          [
            1,
            6,
            "46655.43",
            "https://www.ey.com/tr_tr/services/tax/sosyal-guvenlikte-gundem/sirkuler/2025/sirkuler-no-2"
          ],
          [
            7,
            12,
            "53919.68",
            "https://www.csgb.gov.tr/cgm/tr/duyurular/08072025/"
          ]
        ]
      },
      "2026": {
        "asgari_ucret_brut": "33030.00",
        "asgari_ucret_kaynak": "https://www.resmigazete.gov.tr/eskiler/2025/12/20251226-6.pdf",
        "sgk_tavan": "297270.00",
        "sgk_tavan_kaynak": "https://www.lexpera.com.tr/mevzuat/genelgeler/prime-esas-kazanclar-alt-ve-ust-sinirlari-ile-bazi-islemlere-esas-tutarlar-konulu-07-01-2026-tarihli-1",
        "ucret_tarifesi": [
          [
            "190000",
            "0.15"
          ],
          [
            "400000",
            "0.20"
          ],
          [
            "1500000",
            "0.27"
          ],
          [
            "5300000",
            "0.35"
          ],
          [
            null,
            "0.40"
          ]
        ],
        "tarife_kaynak": "https://www.memurlar.net/haber/1155986/2026-gelir-vergisi-dilimlerini-gosteren-teblig-r-g-de-yayimlandi.html",
        "kidem_tavani": [
          [
            1,
            6,
            "64948.77",
            "https://www.memurlar.net/haber/1156448/2026-yili-mali-ve-sosyal-haklar-genelgesi-yayimlandi.html"
          ],
          [
            7,
            12,
            "73729.87",
            "https://www.alomaliye.com/2026/07/03/2026-ii-donem-kidem-tazminati-tavani-aciklandi/"
          ]
        ]
      }
    },
    "sgk_isci_orani": "0.14",
    "issizlik_isci_orani": "0.01",
    "damga_vergisi_orani": "0.00759",
    "damga_kaynak": "https://cdn.gib.gov.tr/api/gibportal-file/file/getFile?objectKey=MEVZUAT_TEBLIGLER%2FUNIVERSAL%2F2025%2F488_Tablo1_01102025.pdf",
    "kdv_oranlari": [
      "1",
      "10",
      "20"
    ],
    "stopaj_oranlari": {
      "serbest_meslek": [
        "0.20",
        "GVK 94/2-b: serbest meslek ödemeleri (noterlere yapılanlar hariç)"
      ],
      "telif": [
        "0.17",
        "GVK 94/2-a: GVK 18 kapsamındaki serbest meslek (telif) işleri"
      ],
      "kira": [
        "0.20",
        "GVK 94/5-a: GVK 70'teki mal ve hakların kiralanması (işyeri kirası vb.)"
      ],
      "kar_payi": [
        "0.15",
        "GVK 94/6-b: tam mükellef kurumların dağıttığı kâr payları (22.12.2024'ten beri)"
      ],
      "yillara_sari_insaat": [
        "0.05",
        "GVK 94/3: yıllara sari inşaat ve onarım işleri, diğer işler (1.4.2025'ten beri)"
      ]
    },
    "ihbar_sureleri": [
      [
        6,
        2
      ],
      [
        18,
        4
      ],
      [
        36,
        6
      ],
      [
        null,
        8
      ]
    ]
  };
  if (typeof module !== "undefined" && module.exports) module.exports = VERI; else kok.TrVergiVeri = VERI;
})(this);
