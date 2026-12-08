// tr_vergi_hesap'ın JavaScript karşılığı (tarayıcı ve Node). Python sürümüyle aynı sonucu verir.
// Para tutarları kayan noktayla değil, Python'un Decimal'i gibi çalışan Dec sınıfıyla hesaplanır.
// Oranlar ve tutarlar veriler.js'ten gelir; o dosya veriler.py'den üretilir.
(function (kok) {
  "use strict";
  const VERI = typeof module !== "undefined" && module.exports ? require("./veriler.js") : kok.TrVergiVeri;

  // ---------------------------------------------------------------- Decimal (Python decimal, 28 hane, bağlam varsayılanları)
  // Para hesabı kayan noktayla yapılmaz. Bu sınıf Python'un decimal modülünün bu pakette kullanılan işlemlerini
  // (toplama, çıkarma, çarpma, bölme, quantize, karşılaştırma, str) aynı yuvarlama ve üs kurallarıyla yapar.
  const HANE = 28;
  const P10 = (n) => 10n ** BigInt(n);
  const basamak = (c) => (c === 0n ? 1 : (c < 0n ? -c : c).toString().length);
  const mutlak = (c) => (c < 0n ? -c : c);

  // c / 10^k, `mod` yuvarlama kuralıyla (işaretli c; kural büyüklüğe uygulanır).
  function bolYuvarla(c, k, mod) {
    if (k <= 0) return c * P10(-k);
    const neg = c < 0n, m = mutlak(c), d = P10(k);
    let q = m / d;
    const r = m % d, iki = r * 2n;
    let yukari;
    if (mod === "yariYukari") yukari = iki >= d;
    else yukari = iki > d || (iki === d && q % 2n === 1n); // yariCift
    if (yukari) q += 1n;
    return neg ? -q : q;
  }

  class Dec {
    constructor(c, e) { this.c = c; this.e = e; }

    static duzelt(c, e) {
      const n = basamak(c);
      if (n > HANE) {
        const at = n - HANE;
        let y = bolYuvarla(c, at, "yariCift");
        let ye = e + at;
        if (basamak(y) > HANE) { y = y / 10n; ye += 1; }
        return new Dec(y, ye);
      }
      return new Dec(c, e);
    }

    static tam(n) { return new Dec(BigInt(n), 0); }

    // Python Decimal(metin) ile uyumlu (NaN/Infinity ve alt çizgi kabul edilmez).
    static dene(metin) {
      const m = /^([+-]?)(\d*)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$/.exec(metin.trim());
      if (!m) return null;
      const [, isaret, tam, kesir = "", us = "0"] = m;
      if (tam === "" && kesir === "") return null;
      let c = BigInt((tam + kesir) || "0");
      if (isaret === "-") c = -c;
      return new Dec(c, parseInt(us, 10) - kesir.length);
    }

    ekle(o) {
      const e = Math.min(this.e, o.e);
      return Dec.duzelt(this.c * P10(this.e - e) + o.c * P10(o.e - e), e);
    }
    cikar(o) { return this.ekle(new Dec(-o.c, o.e)); }
    carp(o) { return Dec.duzelt(this.c * o.c, this.e + o.e); }
    // Python'un Decimal bölmesiyle aynı adımlar (_divide).
    bol(o) {
      if (o.c === 0n) throw new RangeError("sıfıra bölme");
      const neg = (this.c < 0n) !== (o.c < 0n);
      const a = mutlak(this.c), b = mutlak(o.c);
      if (a === 0n) return new Dec(0n, Math.max(this.e - o.e, -HANE * 4));
      const kayma = basamak(b) - basamak(a) + HANE + 1;
      let e = this.e - o.e - kayma;
      let q, r;
      if (kayma >= 0) { const s = a * P10(kayma); q = s / b; r = s % b; } else { const bb = b * P10(-kayma); q = a / bb; r = a % bb; }
      if (r !== 0n) { if (q % 5n === 0n) q += 1n; } else {
        const ideal = this.e - o.e;
        while (e < ideal && q % 10n === 0n) { q /= 10n; e += 1; }
      }
      return Dec.duzelt(neg ? -q : q, e);
    }
    // Kuruş gibi sabit ondalığa yuvarlar: yariYukari (ROUND_HALF_UP) ya da yariCift (ROUND_HALF_EVEN).
    nicele(us, mod) {
      if (this.e >= us) return new Dec(this.c * P10(this.e - us), us);
      return new Dec(bolYuvarla(this.c, us - this.e, mod), us);
    }
    kes() { // int(): sıfıra doğru
      if (this.e >= 0) return this.c * P10(this.e);
      const q = mutlak(this.c) / P10(-this.e);
      return this.c < 0n ? -q : q;
    }
    tamMi() { return this.e >= 0 || this.c % P10(-this.e) === 0n; }
    normalle() {
      if (this.c === 0n) return new Dec(0n, 0);
      const f = Dec.duzelt(this.c, this.e);
      let c = f.c, e = f.e;
      while (c % 10n === 0n) { c /= 10n; e += 1; }
      return new Dec(c, e);
    }
    karsilastir(o) {
      const e = Math.min(this.e, o.e);
      const a = this.c * P10(this.e - e), b = o.c * P10(o.e - e);
      return a < b ? -1 : a > b ? 1 : 0;
    }
    esit(o) { return this.karsilastir(o) === 0; }
    kucuk(o) { return this.karsilastir(o) < 0; }
    buyuk(o) { return this.karsilastir(o) > 0; }
    sifirMi() { return this.c === 0n; }
    mutlak() { return new Dec(mutlak(this.c), this.e); }
    // Python str(Decimal)
    toString() {
      const neg = this.c < 0n, coeff = mutlak(this.c).toString();
      const solBasamak = this.e + coeff.length;
      let nokta = (this.e <= 0 && solBasamak > -6) ? solBasamak : 1;
      let tam, kesir;
      if (nokta <= 0) { tam = "0"; kesir = "." + "0".repeat(-nokta) + coeff; }
      else if (nokta >= coeff.length) { tam = coeff + "0".repeat(nokta - coeff.length); kesir = ""; }
      else { tam = coeff.slice(0, nokta); kesir = "." + coeff.slice(nokta); }
      const us = solBasamak - nokta;
      const sonek = us !== 0 ? "E" + (us > 0 ? "+" : "-") + Math.abs(us) : "";
      return (neg ? "-" : "") + tam + kesir + sonek;
    }
    // Python format(d, "f"): üssüz, tüm basamaklar
    duz() {
      const neg = this.c < 0n, coeff = mutlak(this.c).toString();
      let s;
      if (this.e >= 0) s = coeff + "0".repeat(this.e);
      else if (-this.e >= coeff.length) s = "0." + "0".repeat(-this.e - coeff.length) + coeff;
      else s = coeff.slice(0, coeff.length + this.e) + "." + coeff.slice(coeff.length + this.e);
      return (neg ? "-" : "") + s;
    }
    // Python f"{d:,.{n}f}" (yarım değerde çifte yuvarlar)
    binlik(n) {
      const d = this.nicele(-n, "yariCift"), neg = d.c < 0n;
      let s = mutlak(d.c).toString().padStart(n + 1, "0");
      const tam = s.slice(0, s.length - n), kesir = s.slice(s.length - n);
      return (neg ? "-" : "") + tam.replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (n > 0 ? "." + kesir : "");
    }
    toJSON() { return this.toString(); }
  }
  const D = (s) => { const d = Dec.dene(String(s)); if (d === null) throw new Error("Decimal: " + s); return d; };
  const topla = (liste, bas) => liste.reduce((t, x) => t.ekle(x), bas === undefined ? Dec.tam(0) : bas);

  // ---------------------------------------------------------------- veri
  class HesapHatasi extends Error {
    constructor(tur, mesaj) { super(mesaj); this.tur = tur; } // "ValueError" | "TypeError" | "VeriYok"
  }
  const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];

  const SGK_ISCI_ORANI = D(VERI.sgk_isci_orani);
  const ISSIZLIK_ISCI_ORANI = D(VERI.issizlik_isci_orani);
  const DAMGA_VERGISI_ORANI = D(VERI.damga_vergisi_orani);
  const KDV_ORANLARI = VERI.kdv_oranlari.map(D);
  const STOPAJ_ORANLARI = {};
  for (const [tur, [oran, aciklama]] of Object.entries(VERI.stopaj_oranlari)) STOPAJ_ORANLARI[tur] = [D(oran), aciklama];
  const YILLAR = {};
  for (const [yil, y] of Object.entries(VERI.yillar)) {
    YILLAR[yil] = {
      yil: parseInt(yil, 10),
      asgariUcretBrut: D(y.asgari_ucret_brut), asgariUcretKaynak: y.asgari_ucret_kaynak,
      sgkTavan: D(y.sgk_tavan), sgkTavanKaynak: y.sgk_tavan_kaynak,
      ucretTarifesi: y.ucret_tarifesi.map(([ust, oran]) => ({ ust: ust === null ? null : D(ust), oran: D(oran) })),
      tarifeKaynak: y.tarife_kaynak,
      kidemTavani: y.kidem_tavani.map(([bas, bit, tutar, kaynak]) => ({ basAy: bas, bitAy: bit, tutar: D(tutar), kaynak })),
    };
  }

  // Python int(): metin ya da sayıyı tam sayıya çevirir, olmuyorsa null.
  function tamSayi(x) {
    if (typeof x === "number") return Number.isFinite(x) ? Math.trunc(x) : null;
    if (typeof x === "string" && /^\s*[+-]?\d+\s*$/.test(x)) return parseInt(x, 10);
    return null;
  }

  function yilVerisi(yil) {
    const k = tamSayi(yil);
    const v = k === null ? undefined : YILLAR[String(k)];
    if (v === undefined) {
      throw new HesapHatasi("VeriYok", yil + " yılı için doğrulanmış veri yok. Mevcut yıllar: " + Object.keys(YILLAR).join(", "));
    }
    return v;
  }

  function kidemTavani(yil, ay) {
    const v = yilVerisi(yil);
    if (typeof ay !== "number") throw new HesapHatasi("TypeError", "ay sayı olmalı: " + ay);
    for (const d of v.kidemTavani) if (d.basAy <= ay && ay <= d.bitAy) return d.tutar;
    throw new HesapHatasi("VeriYok", yil + "/" + String(ay).padStart(2, "0") + " dönemi için kıdem tazminatı tavanı yok");
  }

  // ---------------------------------------------------------------- yardımcılar
  const KURUS_US = -2;
  const KURUS = new Dec(1n, -2);
  const SIFIR = Dec.tam(0);
  const kurus = (x) => x.nicele(KURUS_US, "yariYukari");

  // Türkçe biçimli metin kabul edilir: "50.000,50". Ondalıklı (kayan noktalı) sayı kabul edilmez.
  function para(deger, ad) {
    ad = ad || "tutar";
    let d;
    if (deger instanceof Dec) d = deger;
    else if (typeof deger === "number") {
      if (!Number.isInteger(deger)) throw new HesapHatasi("TypeError", ad + " float olamaz; metin kullan (ör. \"50000.50\")");
      d = Dec.tam(deger);
    } else if (typeof deger === "string") {
      let s = deger.trim().replace(/ /g, "").replace(/TL/g, "").replace(/₺/g, "");
      if (s.includes(",")) s = s.replace(/\./g, "").replace(/,/g, ".");
      else if ((s.split(".").length - 1) > 1 || (s.includes(".") && s.slice(s.lastIndexOf(".") + 1).length === 3)) s = s.replace(/\./g, "");
      d = Dec.dene(s);
      if (d === null) throw new HesapHatasi("ValueError", ad + " sayı değil: '" + deger + "'");
    } else throw new HesapHatasi("TypeError", ad + " sayı olmalı: " + deger);
    return d;
  }
  function pozitif(deger, ad) {
    const d = para(deger, ad);
    if (d.kucuk(SIFIR)) throw new HesapHatasi("ValueError", ad + " negatif olamaz");
    return d;
  }
  function ayKontrol(ay) {
    const a = tamSayi(ay);
    if (a === null) throw new HesapHatasi("ValueError", "ay sayı değil: " + ay);
    if (!(a >= 1 && a <= 12)) throw new HesapHatasi("ValueError", "ay 1-12 arasında olmalı: " + a);
    return a;
  }
  const enAz = (a, b) => (b.kucuk(a) ? b : a);
  const enCok = (a, b) => (b.buyuk(a) ? b : a);

  // ---------------------------------------------------------------- gelir vergisi
  function dilimVergileri(bas, son, tarife) {
    const parcalar = [];
    let alt = SIFIR;
    for (const d of tarife) {
      const ust = d.ust !== null ? d.ust : son;
      const s = enCok(bas, alt), e = enAz(son, ust);
      if (e.buyuk(s)) parcalar.push(e.cikar(s).carp(d.oran));
      alt = ust;
      if (!alt.kucuk(son)) break;
    }
    return parcalar;
  }

  function gelirVergisi(matrah, yil, oncekiKumulatif) {
    const v = yilVerisi(yil);
    const m = pozitif(matrah, "matrah");
    const once = pozitif(oncekiKumulatif === undefined ? 0 : oncekiKumulatif, "onceki_kumulatif");
    return topla(dilimVergileri(once, once.ekle(m), v.ucretTarifesi).map(kurus));
  }

  function asgariMatrah(yil) {
    const a = yilVerisi(yil).asgariUcretBrut;
    return a.cikar(kurus(a.carp(SGK_ISCI_ORANI))).cikar(kurus(a.carp(ISSIZLIK_ISCI_ORANI)));
  }

  // ---------------------------------------------------------------- bordro
  function bruttenNete(brut, yil, ay, o) {
    o = o || {};
    const istisna = o.istisna === undefined ? true : o.istisna;
    const v = yilVerisi(yil);
    ay = ayKontrol(ay === undefined ? 1 : ay);
    const b = pozitif(brut, "brut");
    const once = pozitif(o.oncekiKumulatif === undefined ? 0 : o.oncekiKumulatif, "onceki_kumulatif");
    const aMatrah = asgariMatrah(yil);
    const aOnce = o.asgariOncekiKumulatif === undefined || o.asgariOncekiKumulatif === null
      ? aMatrah.carp(Dec.tam(ay - 1)) : pozitif(o.asgariOncekiKumulatif, "asgari_onceki_kumulatif");

    const pek = enAz(b, v.sgkTavan);
    const sgk = kurus(pek.carp(SGK_ISCI_ORANI));
    const iss = kurus(pek.carp(ISSIZLIK_ISCI_ORANI));
    const matrah = b.cikar(sgk).cikar(iss);

    const gv = gelirVergisi(matrah, yil, once);
    let gvIst = istisna ? gelirVergisi(aMatrah, yil, aOnce) : D("0.00");
    gvIst = enAz(gvIst, gv);
    const gvOdenen = gv.cikar(gvIst);

    const dv = kurus(b.carp(DAMGA_VERGISI_ORANI));
    const dvIst = istisna ? enAz(kurus(v.asgariUcretBrut.carp(DAMGA_VERGISI_ORANI)), dv) : D("0.00");
    const dvOdenen = dv.cikar(dvIst);

    const net = b.cikar(sgk).cikar(iss).cikar(gvOdenen).cikar(dvOdenen);
    return {
      yil: tamSayi(yil), ay, ayAdi: AYLAR[ay - 1], brut: b, sgkIsci: sgk, issizlikIsci: iss,
      gelirVergisiMatrahi: matrah, kumulatifMatrah: once.ekle(matrah),
      gelirVergisiHesaplanan: gv, gelirVergisiIstisnasi: gvIst, gelirVergisi: gvOdenen,
      damgaVergisiHesaplanan: dv, damgaVergisiIstisnasi: dvIst, damgaVergisi: dvOdenen,
      net, asgariKumulatifMatrah: aOnce.ekle(istisna ? aMatrah : SIFIR),
      kesintilerToplami: b.cikar(net),
    };
  }

  function yillikBordro(brut, yil, o) {
    o = o || {};
    const istisna = o.istisna === undefined ? true : o.istisna;
    const bas = ayKontrol(o.baslangicAyi === undefined ? 1 : o.baslangicAyi);
    const bit = (o.bitisAyi === undefined || o.bitisAyi === null) ? 12 : ayKontrol(o.bitisAyi);
    if (bit < bas) throw new HesapHatasi("ValueError", "bitis_ayi, baslangic_ayi'ndan küçük olamaz");
    let brutler;
    if (Array.isArray(brut)) {
      if (brut.length !== 12) throw new HesapHatasi("ValueError", "brut listesi 12 aylık olmalı");
      brutler = brut.slice();
    } else brutler = new Array(12).fill(brut);
    const aMatrah = asgariMatrah(yil);
    let aOnce = o.asgariOncekiKumulatif === undefined || o.asgariOncekiKumulatif === null
      ? null : pozitif(o.asgariOncekiKumulatif, "asgari_onceki_kumulatif");
    const sonuc = [];
    let kum = pozitif(o.oncekiKumulatif === undefined ? 0 : o.oncekiKumulatif, "onceki_kumulatif");
    for (let ay = bas; ay <= bit; ay++) {
      const aK = aOnce === null ? aMatrah.carp(Dec.tam(ay - bas)) : aOnce;
      const b = bruttenNete(brutler[ay - 1], yil, ay, { oncekiKumulatif: kum, asgariOncekiKumulatif: aK, istisna });
      sonuc.push(b);
      kum = b.kumulatifMatrah;
      if (aOnce !== null && istisna) aOnce = aOnce.ekle(aMatrah);
    }
    return sonuc;
  }

  function nettenBrute(net, yil, ay, o) {
    o = o || {};
    const hedef = pozitif(net, "net");
    const kw = { oncekiKumulatif: o.oncekiKumulatif, asgariOncekiKumulatif: o.asgariOncekiKumulatif, istisna: o.istisna };
    const alt = hedef;
    let ust = hedef.carp(Dec.tam(3)).ekle(Dec.tam(1000));
    while (bruttenNete(ust, yil, ay, kw).net.kucuk(hedef)) ust = ust.carp(Dec.tam(2));
    let altK = alt.bol(KURUS).kes(), ustK = ust.bol(KURUS).kes() + 1n;
    while (altK < ustK) {
      const orta = (altK + ustK) / 2n;
      if (!bruttenNete(new Dec(orta, 0).carp(KURUS), yil, ay, kw).net.kucuk(hedef)) ustK = orta; else altK = orta + 1n;
    }
    return bruttenNete(new Dec(altK, 0).carp(KURUS), yil, ay, kw);
  }

  // Komut satırındaki `net-brut` gibi: istenen ayda verilen neti veren brüt. Kümülatif verilmediyse
  // yıl başından beri aynı brüt çalışıldığı varsayılır (önceki ayların matrahı buna göre bulunur).
  function nettenBruteAy(net, yil, ay, kumulatif) {
    const kum = kumulatif === undefined || kumulatif === null ? null : para(kumulatif, "kumulatif");
    ay = tamSayi(ay);
    if (kum !== null || ay === 1) return nettenBrute(net, yil, ay, { oncekiKumulatif: kum === null ? 0 : kum });
    let b = nettenBrute(net, yil, ay);
    for (let i = 0; i < 30; i++) {
      const onceki = yillikBordro(b.brut, yil, { bitisAyi: ay - 1 });
      const yeni = nettenBrute(net, yil, ay, { oncekiKumulatif: onceki[onceki.length - 1].kumulatifMatrah });
      if (yeni.brut.esit(b.brut)) return yeni;
      b = yeni;
    }
    return b;
  }

  // ---------------------------------------------------------------- kıdem / ihbar
  function sure(yil, ay, gun) {
    const s = [yil, ay, gun].map((x) => {
      const k = tamSayi(x === undefined ? 0 : x);
      if (k === null) throw new HesapHatasi("ValueError", "çalışma süresi sayı olmalı");
      return k;
    });
    if (Math.min(...s) < 0) throw new HesapHatasi("ValueError", "çalışma süresi negatif olamaz");
    return s;
  }

  function kidemTazminati(giydirilmisBrutUcret, yil, ay, o) {
    o = o || {};
    const tavan = kidemTavani(yil, ay);
    const ucret = pozitif(giydirilmisBrutUcret, "giydirilmis_brut_ucret");
    const [hy, ha, hg] = sure(o.hizmetYil, o.hizmetAy, o.hizmetGun);
    const sureYil = Dec.tam(hy).ekle(Dec.tam(ha).bol(Dec.tam(12))).ekle(Dec.tam(hg).bol(Dec.tam(365)));
    const esas = enAz(ucret, tavan);
    const brut = kurus(esas.carp(sureYil));
    const dv = kurus(brut.carp(DAMGA_VERGISI_ORANI));
    return { brut, damgaVergisi: dv, net: brut.cikar(dv), esasUcret: esas, giydirilmisBrutUcret: ucret, tavan,
      tavanaTakildi: ucret.buyuk(tavan), hizmetSuresiYil: sureYil };
  }

  function ihbarSuresiHafta(hizmetYil, hizmetAy, hizmetGun) {
    const [hy, ha, hg] = sure(hizmetYil, hizmetAy, hizmetGun);
    const ay = hy * 12 + ha;
    if (ay < 6) return 2;
    if (ay < 18 || (ay === 18 && hg === 0)) return 4;
    if (ay < 36 || (ay === 36 && hg === 0)) return 6;
    return 8;
  }

  function ihbarTazminati(giydirilmisBrutUcret, yil, o) {
    o = o || {};
    yilVerisi(yil);
    const ucret = pozitif(giydirilmisBrutUcret, "giydirilmis_brut_ucret");
    const hafta = ihbarSuresiHafta(o.hizmetYil, o.hizmetAy, o.hizmetGun);
    const gun = hafta * 7;
    const brut = kurus(ucret.carp(Dec.tam(gun)).bol(Dec.tam(30)));
    const gv = gelirVergisi(brut, yil, o.oncekiKumulatif === undefined ? 0 : o.oncekiKumulatif);
    const dv = kurus(brut.carp(DAMGA_VERGISI_ORANI));
    return { brut, gelirVergisi: gv, damgaVergisi: dv, net: brut.cikar(gv).cikar(dv), ihbarSuresiHafta: hafta, ihbarSuresiGun: gun };
  }

  // ---------------------------------------------------------------- KDV / stopaj
  function kdvOrani(oran) {
    const o = para(oran, "oran");
    if (!KDV_ORANLARI.some((k) => k.esit(o))) throw new HesapHatasi("ValueError", "KDV oranı 1, 10 ya da 20 olmalı");
    return o;
  }
  function kdvEkle(haric, oran) {
    const h = pozitif(haric, "haric"), o = kdvOrani(oran === undefined ? 20 : oran);
    const k = kurus(h.carp(o).bol(Dec.tam(100)));
    return { haric: h, kdv: k, dahil: h.ekle(k), oran: o };
  }
  function kdvAyir(dahil, oran) {
    const d = pozitif(dahil, "dahil"), o = kdvOrani(oran === undefined ? 20 : oran);
    const h = kurus(d.bol(Dec.tam(1).ekle(o.bol(Dec.tam(100)))));
    return { haric: h, kdv: d.cikar(h), dahil: d, oran: o };
  }
  function stopaj(tutar, tur, o) {
    tur = tur === undefined ? "serbest_meslek" : tur;
    o = o || {};
    if (!Object.prototype.hasOwnProperty.call(STOPAJ_ORANLARI, tur)) {
      throw new HesapHatasi("ValueError", "bilinmeyen stopaj türü: '" + tur + "'. Seçenekler: " + Object.keys(STOPAJ_ORANLARI).join(", "));
    }
    const oran = STOPAJ_ORANLARI[tur][0];
    const t = pozitif(tutar, "tutar");
    if (o.netUzerinden) {
      const brut = kurus(t.bol(Dec.tam(1).cikar(oran)));
      return { brut, stopaj: brut.cikar(t), net: t, oran, tur };
    }
    const s = kurus(t.carp(oran));
    return { brut: t, stopaj: s, net: t.cikar(s), oran, tur };
  }

  // 40207.53 -> "40.207,53"
  const tl = (x) => x.binlik(2).replace(/,/g, "X").replace(/\./g, ",").replace(/X/g, ".");

  const api = {
    Dec, D, HesapHatasi, AYLAR, YILLAR, KDV_ORANLARI, STOPAJ_ORANLARI, SGK_ISCI_ORANI, ISSIZLIK_ISCI_ORANI, DAMGA_VERGISI_ORANI,
    DAMGA_KAYNAK: VERI.damga_vergisi_kaynak || VERI.damga_kaynak,
    yilVerisi, kidemTavani, para, gelirVergisi, bruttenNete, yillikBordro, nettenBrute, nettenBruteAy,
    kidemTazminati, ihbarSuresiHafta, ihbarTazminati, kdvEkle, kdvAyir, stopaj, tl,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else kok.TrVergiHesap = api;
})(this);
