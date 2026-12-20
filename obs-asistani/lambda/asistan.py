"""Sohbet motoru.

1. Mesaj sadeleştirilir (Türkçe karakter, ek ve yazım hatası toleransı).
2. Puanlamayla konu bulunur; ders ve gün adı ayıklanır; "peki yarın?" gibi sorularda önceki konu kullanılır.
3. Yanıt öğrencinin gerçek kaydından üretilir: metin + kart + öneri + (onay isteyen) işlem düğmesi.
4. Konu anlaşılamazsa ve yapay zekâ açıksa soru Claude'a gider (yapayzeka.py).
"""
import difflib
import re
from datetime import date, timedelta

import obs
import veri
from veri import AYARLAR, BELGELER, BILGI, GUNLER, GUZ, OGRENCILER, tarih_yaz

_HARITA = str.maketrans("çğıöşüâîûÇĞIİÖŞÜ", "cgiosuaiucgiiosu")


def sadelestir(metin):
    metin = metin.translate(_HARITA).lower()
    return " ".join(re.findall(r"[a-z0-9]+", metin))


# Kök ifadeler; kelimenin başıyla eşleşir, böylece Türkçe ekler sorun olmaz.
NIYETLER = {
    "hedef": [("kac almal", 7), ("kac almam", 7), ("kac gerek", 6), ("kac lazim", 6), ("gecmek icin", 7),
              ("gecmem icin", 7), ("gecer miyim", 7), ("gecebilir miyim", 7), ("gecerim", 4), ("hedef", 3)],
    "gno": [("ortalama", 5), ("gno", 6), ("agno", 6), ("gano", 6), ("gpa", 6)],
    "devamsizlik": [("devamsiz", 7), ("yoklama", 5), ("kac saat gelmed", 6), ("devam durum", 6), ("kac hak", 4)],
    "belge_durum": [("belge durum", 8), ("talebim", 5), ("taleplerim", 6), ("belgem ne zaman", 8), ("belgem hazir", 8)],
    "belge": [("belge", 4), ("transkript", 6), ("ogrenci belgesi", 6), ("disiplin", 5), ("askerlik", 5),
              ("tecil", 5), ("staj form", 7), ("sinav giris", 7)],
    "notlar": [("not", 3), ("notum", 5), ("notlar", 5), ("vize not", 6), ("final not", 6), ("vizem", 4),
               ("kac aldim", 6), ("sinav sonuc", 6), ("sonuclar", 4), ("harf", 3)],
    "sinav": [("sinav", 3), ("sinav takvim", 5), ("vize", 3), ("final", 3), ("butunleme", 5), ("sinavim", 4)],
    "secim": [("ders sec", 7), ("hangi dersleri alabil", 8), ("acilan ders", 7), ("bahar", 4), ("secmeli", 5),
              ("gelecek donem", 6), ("sonraki donem", 6)],
    "kayit": [("ders kayd", 7), ("ders kayit", 7), ("kayit yenile", 7), ("ekle sil", 7), ("ders birak", 5), ("ders ekle", 6)],
    "program": [("program", 4), ("ders program", 6), ("dersim", 4), ("derslerim", 4), ("hangi ders", 4), ("ders var", 5),
                ("ders yok", 4), ("siradaki ders", 7), ("sonraki ders", 7), ("derslik", 5), ("hangi sinif", 5), ("nerede isle", 4)],
    "yemek": [("yemek", 5), ("yemekhane", 6), ("menu", 5), ("ogle yeme", 5), ("rezervasyon", 5), ("bakiye", 5), ("ne yesem", 6)],
    "harc": [("harc", 6), ("katki pay", 6), ("odeme", 5), ("borc", 6), ("ucret", 4), ("yatir", 3)],
    "danisman": [("danisman", 6), ("randevu", 6), ("gorusme", 4), ("hocama mesaj", 6)],
    "duyuru": [("duyuru", 6), ("haber", 3), ("yenilik", 3)],
    "takvim": [("akademik takvim", 8), ("takvim", 3), ("donem ne zaman", 6), ("tatil", 4), ("dersler ne zaman bit", 8),
               ("donem bit", 6)],
    "kutuphane": [("kutuphane", 7), ("kitap", 4), ("odunc", 5)],
    "staj": [("staj", 5)],
    "mezuniyet": [("mezun", 6), ("akts", 3), ("kac kredi", 5), ("kalan ders", 5), ("diploma", 5)],
    "profil": [("numaram", 3), ("bilgilerim", 5), ("profil", 5), ("telefon", 4), ("eposta", 4), ("e posta", 4), ("bolumum", 4)],
    "sifre": [("sifre", 6), ("parola", 6), ("giris yapam", 6)],
    "selam": [("merhaba", 3), ("selam", 3), ("gunaydin", 3), ("iyi gunler", 3), ("iyi aksam", 3), ("naber", 3), ("nasilsin", 3)],
    "tesekkur": [("tesekkur", 4), ("sagol", 4), ("sag ol", 4), ("eyvallah", 4)],
    "yardim": [("yardim", 4), ("neler yap", 6), ("ne yapabil", 6), ("ne sorabil", 6), ("konular", 4), ("kimsin", 5)],
}
ESIK = 3
GENEL = {"sinav", "kayit", "yemek", "kutuphane", "belge", "takvim", "selam", "tesekkur", "yardim", "sifre", "duyuru"}

ONERILER = {
    "program": ["Yarın hangi derslerim var?", "Devamsızlığım ne durumda?"],
    "notlar": ["Finalden kaç almalıyım?", "Ortalamam kaç?"],
    "gno": ["Mezuniyetime ne kaldı?", "Transkript istiyorum"],
    "hedef": ["BB için kaç almalıyım?", "Final sınavlarım ne zaman?"],
    "devamsizlik": ["Bu haftaki ders programım", "Danışmanımdan randevu al"],
    "sinav": ["Finalden kaç almalıyım?", "Bütünleme ne zaman?"],
    "yemek": ["Yarın yemekte ne var?", "Kart bakiyem ne kadar?"],
    "belge": ["Belge taleplerim ne durumda?", "Öğrenci belgesi istiyorum"],
    "secim": ["Ders kaydı nasıl yapılır?", "Danışmanım kim?"],
}
VARSAYILAN_ONERI = ["Bugün hangi derslerim var?", "Notlarım", "Sınav takvimi", "Yemekte ne var?"]
MISAFIR_ONERI = ["Sınav takvimi ne zaman?", "Yemekhane saatleri", "Ders kaydı nasıl yapılır?", "Kütüphane saatleri"]


# ---------- Anlama ----------

def _kelime_uyar(kelime, kok):
    if kelime.startswith(kok):
        return True
    # Uzun köklerde tek harflik yazım hatasına izin ver: "devamsızlık" ~ "devamszlık"
    return len(kok) >= 6 and kelime[0] == kok[0] and difflib.SequenceMatcher(None, kelime[:len(kok)], kok).ratio() >= 0.83


def _ifade_var(kelimeler, ifade):
    parca = ifade.split()
    return any(all(_kelime_uyar(kelimeler[i + j], p) for j, p in enumerate(parca))
               for i in range(len(kelimeler) - len(parca) + 1))


def niyet_bul(metin):
    """(niyet, puan) döner; eşitlikte NIYETLER'deki sıra belirler."""
    kelimeler = sadelestir(metin).split()
    en_iyi, en_puan = None, 0
    for niyet, ifadeler in NIYETLER.items():
        puan = sum(p for ifade, p in ifadeler if _ifade_var(kelimeler, ifade))
        if puan > en_puan:
            en_iyi, en_puan = niyet, puan
    return (en_iyi, en_puan) if en_puan >= ESIK else (None, en_puan)


_ATLA = {"giris", "ve", "ders", "dersi", "sistemleri", "yonetim", "ilkeleri", "tarihi", "muhendisligi", "bilgisayar",
         "bulut", "bilisim", "bilisimde", "yuksek"}  # birden çok derste geçen veya gündelik kelimeler
# Ders adının kendisinde bu haliyle geçmeyen günlük söyleyişler.
_KISA_AD = {"BBT-3203": ["mimari"], "BBT-3209": ["guvenlik"], "MYO-3003": ["proje"]}
_EKLER = {"", "de", "da", "den", "dan", "te", "ta", "ten", "tan", "nin", "nun", "in", "yi", "yu", "i", "ye", "ya"}


def _ad_uyar(kelime, parca):
    # Kısa adlar yalnızca bilinen eklerle eşleşir: "veri", "verir misin" ile karışmasın.
    if len(parca) <= 5:
        return kelime.startswith(parca) and kelime[len(parca):] in _EKLER
    # Yazım hatası payı yalnızca uzun adlarda: "toplam" ile "Toplum" karışmasın.
    return _kelime_uyar(kelime, parca[:7]) if len(parca) > 6 else kelime.startswith(parca)


def ders_bul(metin, kodlar):
    """Mesajda adı veya kodu geçen dersi bulur."""
    kelimeler = [k for k in sadelestir(metin).split() if k not in _ATLA]
    bitisik = "".join(kelimeler)
    en_iyi, en_puan = None, 0
    for kod in kodlar:
        if sadelestir(kod).replace(" ", "") in bitisik or kod.split("-")[-1] in kelimeler:
            return kod
        ad = [k for k in sadelestir(GUZ[kod]["ad"]).split() if k not in _ATLA and len(k) > 2]
        puan = sum(1 for a in ad if any(_ad_uyar(k, a) for k in kelimeler))
        puan = puan or any(_kelime_uyar(k, a) for a in _KISA_AD.get(kod, ()) for k in kelimeler)
        if puan > en_puan:
            en_iyi, en_puan = kod, puan
    return en_iyi


def gun_bul(metin, bugun):
    """Mesajdaki günü tarih olarak döner."""
    for kelime in sadelestir(metin).split():
        if kelime in ("bugun", "bugunku", "simdi"):
            return bugun
        if kelime.startswith("yarin"):
            return bugun + timedelta(days=1)
        if kelime in ("obur", "ertesi"):
            return bugun + timedelta(days=2)
        for ad in sorted(GUNLER, key=len, reverse=True):
            if kelime.startswith(sadelestir(ad)):
                return bugun + timedelta(days=(GUNLER.index(ad) - bugun.weekday()) % 7)
    return None


# ---------- Yanıt yapı taşları ----------

def _yanit(metin, kartlar=None, oneriler=None, eylemler=None, **ek):
    return {"reply": metin, "kartlar": kartlar or [], "oneriler": oneriler, "eylemler": eylemler or [], **ek}


def _liste(baslik, ogeler):
    return {"tur": "liste", "baslik": baslik, "ogeler": ogeler}


def _oge(baslik, alt="", etiket=None, ton="mavi"):
    return {"baslik": baslik, "alt": alt, "etiket": etiket, "ton": ton}


def _git(sayfa, etiket):
    return {"etiket": etiket, "git": sayfa}


def _islem(etiket, islem, **v):
    return {"etiket": etiket, "islem": islem, "veri": v}


def _sayi(x):
    return f"{x:.2f}".replace(".", ",")


def _kalan(gun, hedef):
    n = (date.fromisoformat(hedef) - gun).days
    return "bugün" if n == 0 else "yarın" if n == 1 else f"{n} gün sonra"


# ---------- Konular ----------

def y_program(s):
    dersler = obs.guncel_dersler(s.no)
    if s.ders:
        d = next(d for d in dersler if d["kod"] == s.ders)
        return _yanit(f"{d['ad']} dersi {GUNLER[d['gun']]} günü {d['bas']} - {d['bit']} arasında, {d['derslik']} dersliğinde. "
                      f"Dersi {d['hoca']} veriyor.", eylemler=[_git("program", "Programı aç")])
    if _ifade_var(s.kelimeler, "sonraki") or _ifade_var(s.kelimeler, "siradaki"):
        yakin = obs.yaklasan_dersler(s.no, s.an)
        if not yakin:
            return _yanit("Önümüzdeki günlerde dersiniz görünmüyor.", eylemler=[_git("program", "Programı aç")])
        g, d = yakin[0]
        return _yanit(f"Sıradaki dersiniz {d['ad']}: {tarih_yaz(g, True)}, {d['bas']}, {d['derslik']}.")
    if s.gun:
        gunun = [d for d in dersler if d["gun"] == s.gun.weekday()]
        baslik = tarih_yaz(s.gun, True)
        if not gunun or obs.hafta_no(s.gun) is None:
            return _yanit(f"{baslik} günü dersiniz yok.", eylemler=[_git("program", "Haftalık program")])
        return _yanit(f"{baslik} günü {len(gunun)} dersiniz var:",
                      [_liste(baslik, [_oge(d["ad"], f"{d['bas']} - {d['bit']} · {d['derslik']}", d["kod"]) for d in gunun])])
    return _yanit(f"Bu dönem {len(dersler)} ders alıyorsunuz:",
                  [_liste("Haftalık program", [_oge(d["ad"], f"{GUNLER[d['gun']]} {d['bas']} - {d['bit']} · {d['derslik']}", d["kod"])
                                               for d in dersler])], eylemler=[_git("program", "Programı aç")])


def y_notlar(s):
    dersler = obs.guncel_dersler(s.no)
    if s.ders:
        d = next(d for d in dersler if d["kod"] == s.ders)
        if d["vize"] is None:
            return _yanit(f"{d['ad']} dersinin vize notu henüz açıklanmadı.")
        dd = d["hedefler"]["DD"]
        ek = f"Geçmek için finalden en az {dd} almanız gerekiyor." if dd else "Bu notla finalden 100 alsanız da geçme sınırına ulaşılamıyor."
        return _yanit(f"{d['ad']} vize notunuz {d['vize']}. {ek}")
    ogeler = [_oge(d["ad"], d["kod"], "Açıklanmadı" if d["vize"] is None else str(d["vize"]),
                   "gri" if d["vize"] is None else "yesil" if d["vize"] >= 50 else "sari") for d in dersler]
    return _yanit("Bu dönemki vize notlarınız:", [_liste(f"Vize notları · {AYARLAR['donem']}", ogeler)],
                  eylemler=[_git("notlar", "Notlar sayfası")])


def y_gno(s):
    g = obs.gno(s.no)
    if g is None:
        return _yanit("Henüz tamamlanmış döneminiz olmadığı için genel not ortalamanız oluşmadı. Güz dönemi kapanınca hesaplanacak.",
                      eylemler=[_git("notlar", "Ortalama hesapla")])
    son = OGRENCILER[s.no]["gecmis"][-1]
    return _yanit(f"Genel not ortalamanız (GNO) {_sayi(g)}. Son tamamlanan dönem ({son['donem']}) ortalamanız "
                  f"{_sayi(obs.ortalama(son['dersler']))}. Bu dönemki tahmini notlarla ne olacağını Notlar sayfasında deneyebilirsiniz.",
                  [{"tur": "gosterge", "baslik": "GNO", "deger": g, "azami": 4, "metin": f"{_sayi(g)} / 4,00"}],
                  eylemler=[_git("notlar", "Ortalama hesapla")])


def y_hedef(s):
    harf = next((k.upper() for k in s.kelimeler if k.upper() in obs.ALT_SINIR and k not in ("ff", "fd")), None)
    hedef = harf or "DD"
    dersler = obs.guncel_dersler(s.no)
    if s.ders:
        dersler = [d for d in dersler if d["kod"] == s.ders]
    ogeler = []
    for d in dersler:
        if d["vize"] is None:
            ogeler.append(_oge(d["ad"], "Vize notu açıklanmadı", "-", "gri"))
            continue
        n = obs.gereken_final(d["vize"], hedef)
        ogeler.append(_oge(d["ad"], f"Vize: {d['vize']}", f"en az {n}" if n else "ulaşılamıyor",
                           "kirmizi" if n is None else "sari" if n >= 75 else "yesil"))
    amac = f"{harf} almak" if harf else "geçmek (DD)"
    return _yanit(f"{amac[0].upper() + amac[1:]} için finalden gereken notlar:", [_liste("Gereken final notu", ogeler)],
                  dipnot=f"Hesap: vize %{AYARLAR['vize_agirlik'] * 100:.0f}, final %{AYARLAR['final_agirlik'] * 100:.0f}, "
                       f"final en az {AYARLAR['final_alt_sinir']}.")


def y_devamsizlik(s):
    dersler = [d for d in obs.guncel_dersler(s.no) if not s.ders or d["kod"] == s.ders]
    ogeler = []
    for d in dersler:
        kalan = d["sinir"] - d["devamsiz"]
        ogeler.append(_oge(d["ad"], f"{d['devamsiz']} / {d['sinir']} saat kullanıldı", f"{kalan} saat kaldı" if kalan > 0 else "Hak doldu",
                           "kirmizi" if kalan <= 0 else "sari" if kalan <= 3 else "yesil"))
    riskli = [d["ad"] for d in dersler if d["sinir"] - d["devamsiz"] <= 3]
    metin = ("Dikkat etmeniz gereken dersler: " + ", ".join(riskli) + ".") if riskli else "Devamsızlık durumunuz iyi görünüyor."
    return _yanit(metin, [_liste("Devamsızlık", ogeler)], eylemler=[_git("dersler", "Derslerimi aç")])


def y_sinav(s):
    k = s.kelimeler
    turler = [t for t, kok in (("Vize", "vize"), ("Final", "final"), ("Bütünleme", "butunleme")) if _ifade_var(k, kok)]
    if _ifade_var(k, "but"):
        turler = turler or ["Bütünleme"]
    donemler = [t for t in veri.AKADEMIK_TAKVIM if t["tur"] == "sinav" and (not turler or t["ad"].split()[0] in turler)]
    satirlar = [f"• {t['ad']}: {tarih_yaz(t['bas'])} - {tarih_yaz(t['bit'])}" +
                (" (tamamlandı)" if t["bit"] < s.bugun.isoformat() else f" ({_kalan(s.bugun, t['bas'])})" if t["bas"] > s.bugun.isoformat() else " (sürüyor)")
                for t in donemler]
    metin = f"{AYARLAR['donem']} dönemi sınav tarihleri:\n" + "\n".join(satirlar) + "\n" + BILGI["sinav_giris"]
    if not s.no:
        return _yanit(metin)
    gelecek = [x for x in obs.sinavlar(s.no) if x["tarih"] >= s.bugun.isoformat()
               and (not turler or x["tur"] in turler) and (not s.ders or x["kod"] == s.ders)]
    if s.ders and gelecek:
        x = gelecek[0]
        return _yanit(f"{x['ad']} {x['tur'].lower()} sınavınız {tarih_yaz(x['tarih'], True)}, saat {x['saat']}, {x['yer']} "
                      f"({_kalan(s.bugun, x['tarih'])}).")
    kart = [_liste("Yaklaşan sınavlarınız", [_oge(x["ad"], f"{tarih_yaz(x['tarih'], True)} · {x['saat']} · {x['yer']}", x["tur"])
                                            for x in gelecek])] if gelecek else []
    return _yanit(metin, kart, eylemler=[_git("sinavlar", "Sınav takvimini aç")])


def y_takvim(s):
    return _yanit("Akademik takvimde öne çıkanlar:",
                  [_liste("Akademik takvim", [_oge(t["ad"], f"{tarih_yaz(t['bas'])} - {tarih_yaz(t['bit'])}",
                                                   "Bitti" if t["bit"] < s.bugun.isoformat() else "Sürüyor" if t["bas"] <= s.bugun.isoformat() else None,
                                                   "gri" if t["bit"] < s.bugun.isoformat() else "yesil") for t in veri.AKADEMIK_TAKVIM])])


def y_kayit(s):
    k = next(t for t in veri.AKADEMIK_TAKVIM if t["ad"].startswith("Bahar dönemi ders kayıt"))
    e = next(t for t in veri.AKADEMIK_TAKVIM if t["ad"].startswith("Ders ekle-sil"))
    metin = ("Ders kaydı adımları:\n1. Ders Kaydı sayfasında açılan dersleri inceleyin.\n2. Çakışma ve AKTS sınırını aşmadan derslerinizi seçin.\n"
             "3. Seçiminizi danışman onayına gönderin.\n\n"
             f"Bahar dönemi kayıtları {tarih_yaz(k['bas'])} - {tarih_yaz(k['bit'])}, ekle-sil haftası {tarih_yaz(e['bas'])} - {tarih_yaz(e['bit'])}. "
             + BILGI["ders_kaydi"])
    return _yanit(metin, eylemler=[_git("kayit", "Ders kaydını aç")] if s.no else [])


def y_secim(s):
    dersler = obs.katalog(s.no)
    ogeler = [_oge(d["ad"], f"{GUNLER[d['gun']]} {d['bas']} · {d['akts']} AKTS", "Dolu" if d["doluMu"] else d["tip"],
                   "kirmizi" if d["doluMu"] else "mavi") for d in dersler]
    return _yanit(f"{AYARLAR['sonraki_donem']} döneminde size açık {len(dersler)} ders var. En fazla {obs.azami_akts(s.no)} AKTS seçebilirsiniz.",
                  [_liste("Açılan dersler", ogeler)], eylemler=[_git("kayit", "Ders seç")])


def y_belge(s):
    m = " ".join(s.kelimeler)
    tur = next((t for kok, t in (("transkript", "transkript"), ("ogrenci belge", "ogrenci_belgesi"), ("disiplin", "disiplin"),
                                 ("askerlik", "askerlik"), ("tecil", "askerlik"), ("staj", "staj_formu"), ("sinav giris", "sinav_giris"))
                if kok in m), None)
    if not s.no:
        return _yanit(BILGI["belge"])
    if tur:
        b = BELGELER[tur]
        return _yanit(f"{b['ad']}: {b['aciklama']} Tahmini hazırlanma süresi: {b['sure']}. Talebi oluşturayım mı?\n\n{BILGI['belge']}",
                      eylemler=[_islem(f"{b['ad']} talep et", "belge_talep", tur=tur), _git("belgeler", "Belgeleri aç")])
    return _yanit(BILGI["belge"] + "\n\nHangi belgeyi istiyorsunuz?",
                  oneriler=[f"{BELGELER[t]['ad']} istiyorum" for t in ("ogrenci_belgesi", "transkript", "askerlik", "disiplin")],
                  eylemler=[_git("belgeler", "Belgeleri aç")])


def y_belge_durum(s):
    b = obs.depo.oku(s.no)["belgeler"]
    if not b:
        return _yanit("Bekleyen belge talebiniz yok.", oneriler=["Öğrenci belgesi istiyorum", "Transkript istiyorum"])
    return _yanit("Belge talepleriniz:", [_liste("Talepler", [_oge(x["ad"], f"{tarih_yaz(x['tarih'])} · No: {x['id']}", x["durum"], "sari") for x in b[:6]])],
                  eylemler=[_git("belgeler", "Belgeleri aç")])


def y_yemek(s):
    if s.no and _ifade_var(s.kelimeler, "bakiye"):
        return _yanit(f"Kampüs kartı bakiyeniz {_sayi(OGRENCILER[s.no]['bakiye'])} TL.")
    saat = _ifade_var(s.kelimeler, "saat") or _ifade_var(s.kelimeler, "kacta")
    if saat and not s.gun:
        return _yanit(BILGI["yemekhane"], eylemler=[_git("yemekhane", "Haftalık menü")] if s.no else [])
    g = s.gun or s.bugun
    yemekler = veri.menu(g)
    metin = ""
    if not yemekler:
        metin = f"{tarih_yaz(g, True)} günü yemekhane kapalı. "
        g = veri.menu_haftasi(g)[0] if g.weekday() > 4 else g
        yemekler = veri.menu(g)
    eylem = []
    if s.no:
        gun = g.isoformat()
        if g >= s.bugun and g in veri.menu_haftasi(s.bugun) and gun not in obs.depo.oku(s.no)["rezervasyonlar"]:
            eylem.append(_islem("Yemeği ayır", "yemek_rezervasyon", tarih=gun, ekle=True))
        eylem.append(_git("yemekhane", "Haftalık menü"))
    return _yanit(f"{metin}{tarih_yaz(g, True)} menüsü: {', '.join(yemekler)}.\n{BILGI['yemekhane']}", eylemler=eylem)


def y_harc(s):
    h = OGRENCILER[s.no]["harc"]
    borc = [x for x in h if x["durum"] == "Bekliyor"]
    metin = (f"Bekleyen {len(borc)} ödemeniz var: toplam {_sayi(sum(x['tutar'] for x in borc))} TL." if borc else "Bekleyen ödemeniz yok.")
    return _yanit(metin, [_liste("Ödemeler", [_oge(x["ad"], f"Son tarih: {tarih_yaz(x['son'])} · {_sayi(x['tutar'])} TL", x["durum"],
                                                   "sari" if x["durum"] == "Bekliyor" else "yesil") for x in h])],
                  eylemler=[_git("odemeler", "Ödemeleri aç")])


def y_danisman(s):
    ad = OGRENCILER[s.no]["danisman"]
    mesaj = re.search(r"mesaj[^:]*:\s*(.+)", s.mesaj, re.S | re.I)
    if mesaj:
        metin = mesaj.group(1).strip()[:1000]
        return _yanit(f"{ad} için şu mesajı kaydedeyim mi?\n\n“{metin}”",
                      eylemler=[_islem("Mesajı gönder", "mesaj_gonder", konu="Asistan üzerinden mesaj", metin=metin)])
    if _ifade_var(s.kelimeler, "randevu") or _ifade_var(s.kelimeler, "gorusme"):
        var = [r for r in obs.depo.oku(s.no)["randevular"] if r["zaman"] >= s.bugun.isoformat()]
        if var:
            z = var[0]["zaman"]
            return _yanit(f"{ad} ile {tarih_yaz(z[:10], True)} saat {z[11:]} için randevunuz var.", eylemler=[_islem("Randevuyu iptal et", "randevu_iptal")])
        saatler = veri.randevu_saatleri(s.bugun)[:4]
        return _yanit(f"{ad} için en yakın görüşme saatleri. Birini seçerseniz randevunuz oluşturulur:",
                      eylemler=[_islem(f"{tarih_yaz(z[:10], True)} {z[11:]}", "randevu_al", zaman=z) for z in saatler])
    return _yanit(f"Danışmanınız {ad}. Randevu alabilir veya “danışmanıma mesaj: ...” yazarak not bırakabilirsiniz.",
                  oneriler=["Danışmanımdan randevu al"], eylemler=[_git("danisman", "Danışman sayfası")])


def y_duyuru(s):
    return _yanit("Son duyurular:", [_liste("Duyurular", [_oge(d["baslik"], tarih_yaz(d["tarih"])) for d in veri.DUYURULAR])])


def y_kutuphane(s):
    return _yanit(BILGI["kutuphane"])


def y_staj(s):
    return _yanit("Staj durumunuz:", [_liste("Stajlar", [_oge(x["ad"], "", x["durum"], "yesil" if x["durum"] == "Tamamlandı" else "sari")
                                                       for x in OGRENCILER[s.no]["staj"]])],
                  eylemler=[_islem("Staj formu talep et", "belge_talep", tur="staj_formu")])


def y_mezuniyet(s):
    m = obs.mezuniyet(s.no)
    ort = f" GNO {_sayi(m['gno'])}; mezuniyet için en az {_sayi(m['gerekenGno'])} gerekiyor." if m["gno"] is not None else ""
    return _yanit(f"Mezuniyet için {m['gerekenAkts']} AKTS gerekiyor; {m['akts']} AKTS tamamladınız, {m['kalan']} AKTS kaldı.{ort}",
                  [{"tur": "gosterge", "baslik": "Tamamlanan AKTS", "deger": m["akts"], "azami": m["gerekenAkts"], "metin": f"{m['akts']} / {m['gerekenAkts']}"}],
                  eylemler=[_git("notlar", "Transkripti gör")])


def y_profil(s):
    o = OGRENCILER[s.no]
    return _yanit(f"{o['ad']} · {s.no}\n{o['fakulte']}, {o['bolum']}\n{o['sinif']}. sınıf, {o['yariyil']}. yarıyıl",
                  eylemler=[_git("profil", "Profili aç")])


def y_sifre(s):
    return _yanit("Şifrenizi ben göremem ve değiştiremem. Şifre yenileme için Öğrenci İşleri'ne (08:30 - 17:00) kimliğinizle başvurabilirsiniz. "
                  "Şifrenizi sohbete yazmayın.")


def y_selam(s):
    ad = f" {OGRENCILER[s.no]['ad'].split()[0]}" if s.no else ""
    return _yanit(f"Merhaba{ad}! Size nasıl yardımcı olabilirim?", oneriler=VARSAYILAN_ONERI if s.no else MISAFIR_ONERI)


def y_tesekkur(s):
    return _yanit("Rica ederim. Başka bir sorunuz olursa buradayım.")


def y_yardim(s):
    return _yanit("Size şu konularda yardımcı olabilirim:\n• Ders programı, devamsızlık ve ders seçimi\n• Notlar, ortalama ve finalden gereken not\n"
                  "• Sınav tarihleri ve akademik takvim\n• Belge talebi ve takibi\n• Yemekhane menüsü ve rezervasyon\n"
                  "• Danışman randevusu ve mesaj\n• Ödemeler, staj, mezuniyet ve kütüphane",
                  oneriler=VARSAYILAN_ONERI if s.no else MISAFIR_ONERI)


def anlasilmadi(s):
    return _yanit("Sorunuzu tam anlayamadım. Dersleriniz, notlarınız, sınavlarınız, belgeleriniz veya yemekhane hakkında sorabilirsiniz.",
                  oneriler=VARSAYILAN_ONERI if s.no else MISAFIR_ONERI, anlasilmadi=True)


YANITLAR = {ad[2:]: f for ad, f in list(globals().items()) if ad.startswith("y_")}


class Soru:
    """Bir mesajın çözümlenmiş hali."""

    def __init__(self, no, mesaj, baglam):
        self.no, self.mesaj, self.an = no, mesaj, veri.simdi()
        self.bugun = self.an.date()
        self.kelimeler = sadelestir(mesaj).split()
        self.niyet, self.puan = niyet_bul(mesaj)
        self.ders = ders_bul(mesaj, OGRENCILER[no]["guncel"]) if no else None
        self.gun = gun_bul(mesaj, self.bugun)
        self.devam = False
        # "Peki yarın?", "ya veritabanı?" gibi kısa devam soruları önceki konuyu sürdürür.
        onceki = baglam.get("niyet") if isinstance(baglam, dict) else None
        if not self.niyet and isinstance(onceki, str) and onceki in YANITLAR and len(self.kelimeler) <= 5 and (self.ders or self.gun or self._harf()):
            self.niyet, self.devam = onceki, True
        elif not self.niyet and self.ders and len(self.kelimeler) <= 4:
            self.niyet = "program"
        elif not self.niyet and self.gun and no and _ifade_var(self.kelimeler, "ders"):
            self.niyet = "program"
        if no and self.devam and not self.ders and not self.gun and self.niyet == "hedef":
            d = baglam.get("ders")
            self.ders = d if isinstance(d, str) and d in OGRENCILER[no]["guncel"] else None

    def _harf(self):
        return any(k.upper() in obs.ALT_SINIR for k in self.kelimeler)


def yanitla(no, mesaj, baglam=None, gecmis=None, kalan_sure=None):
    s = Soru(no, mesaj, baglam)
    # Kısa ve net sorular kurallarla anında yanıtlanır; uzun veya belirsiz olanlar yapay zekâya gider.
    belirsiz = not s.niyet or (len(s.kelimeler) > 12 and not s.devam)
    if no and belirsiz:
        import yapayzeka
        sonuc = yapayzeka.yanitla(no, mesaj, gecmis, kalan_sure)
        if sonuc:
            return {**_yanit(sonuc["metin"], eylemler=sonuc["eylemler"]), "oneriler": [], "baglam": {}, "kaynak": "yapay_zeka"}
    if s.niyet and not no and s.niyet not in GENEL:
        sonuc = _yanit("Bu bilgi size özel olduğu için önce öğrenci girişi yapmanız gerekiyor.", oneriler=MISAFIR_ONERI)
    else:
        sonuc = YANITLAR[s.niyet](s) if s.niyet else anlasilmadi(s)
    if sonuc["oneriler"] is None:
        sonuc["oneriler"] = (ONERILER.get(s.niyet, VARSAYILAN_ONERI[:3]) if no else MISAFIR_ONERI)
    sonuc["oneriler"] = [o for o in sonuc["oneriler"] if sadelestir(o) != sadelestir(mesaj)]
    return {**sonuc, "baglam": {"niyet": s.niyet, "ders": s.ders}, "kaynak": "kural"}
