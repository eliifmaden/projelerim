"""OBS iş kuralları: ortalama hesabı, panel verisi ve öğrenci işlemleri."""
import math
import re
import secrets
from datetime import date, timedelta

import depo
import veri
from veri import AYARLAR, BAHAR, BELGELER, GUZ, HARFLER, OGRENCILER, SINAVLAR

KATSAYI = {h: k for h, k, _ in HARFLER}
ALT_SINIR = {h: p for h, _, p in HARFLER}


class IslemHatasi(Exception):
    """Öğrenciye olduğu gibi gösterilebilecek hata."""


# ---------- Hesaplar ----------

def ortalama(dersler):
    akts = sum(d["akts"] for d in dersler)
    if not akts:
        return None
    return round(sum(d["akts"] * KATSAYI[d["harf"]] for d in dersler) / akts + 1e-9, 2)


def son_notlar(gecmis):
    """Tekrar alınan derslerde yalnızca son not sayılır."""
    son = {}
    for donem in gecmis:
        for d in donem["dersler"]:
            son[d["kod"]] = d
    return list(son.values())


def gno(no):
    return ortalama(son_notlar(OGRENCILER[no]["gecmis"]))


def kazanilan_akts(no):
    return sum(d["akts"] for d in son_notlar(OGRENCILER[no]["gecmis"]) if KATSAYI[d["harf"]] >= 1.0)


def devam_siniri(ders):
    return int(ders_saati(ders) * AYARLAR["hafta_sayisi"] * AYARLAR["devamsizlik_orani"])


def ders_saati(ders):
    return int(ders["bit"][:2]) - int(ders["bas"][:2]) + (1 if ders["bit"][3:] > ders["bas"][3:] else 0)


def gereken_final(vize, harf="DD"):
    """Hedef harf için gereken en düşük final notu; 100'ü aşarsa None."""
    # Kayan nokta hatası 62,0000001'i 63'e yuvarlamasın diye önce yuvarlanır.
    gereken = round((ALT_SINIR[harf] - AYARLAR["vize_agirlik"] * vize) / AYARLAR["final_agirlik"], 6)
    gereken = max(math.ceil(gereken), AYARLAR["final_alt_sinir"])
    return gereken if gereken <= 100 else None


def azami_akts(no):
    g = gno(no)
    return AYARLAR["azami_akts_yuksek"] if g and g >= AYARLAR["yuksek_gno"] else AYARLAR["azami_akts"]


def cakisiyor(a, b):
    return a["gun"] == b["gun"] and a["bas"] < b["bit"] and b["bas"] < a["bit"]


# ---------- Listeler ----------

def guncel_dersler(no):
    liste = []
    for kod, (vize, devamsiz) in OGRENCILER[no]["guncel"].items():
        d = GUZ[kod]
        liste.append({"kod": kod, **{k: d[k] for k in ("ad", "akts", "gun", "bas", "bit", "derslik", "hoca", "tip")},
                      "vize": vize, "devamsiz": devamsiz, "sinir": devam_siniri(d),
                      "hedefler": {h: gereken_final(vize, h) for h in ("DD", "CC", "BB", "AA")} if vize is not None else None})
    return sorted(liste, key=lambda d: (d["gun"], d["bas"]))


def sinavlar(no):
    liste = []
    for kod in OGRENCILER[no]["guncel"]:
        vize, final, saat, yer = SINAVLAR[kod]
        for tur, tarih in (("Vize", vize), ("Final", final)):
            liste.append({"kod": kod, "ad": GUZ[kod]["ad"], "tur": tur, "tarih": tarih, "saat": saat, "yer": yer})
    return sorted(liste, key=lambda s: (s["tarih"], s["saat"]))


def katalog(no):
    """Sonraki dönem açılan dersler ve öğrenci için engelleri."""
    gecilen = {d["kod"] for d in son_notlar(OGRENCILER[no]["gecmis"]) if KATSAYI[d["harf"]] >= 1.0}
    liste = []
    for kod, d in BAHAR.get(OGRENCILER[no]["yariyil"] + 1, {}).items():
        uyari = None
        if d["onkosul"] and d["onkosul"] not in gecilen:
            uyari = f"Ön koşul: bu dönem aldığınız {GUZ[d['onkosul']]['ad']} dersini geçmeniz gerekir."
        liste.append({"kod": kod, **d, "doluMu": d["dolu"] >= d["kontenjan"], "uyari": uyari})
    return liste


def hafta_no(gun):
    """Dönemin kaçıncı ders haftası; dönem dışındaysa None."""
    fark = (gun - date.fromisoformat(AYARLAR["ders_baslangic"])).days
    hafta = fark // 7 + 1
    return hafta if 1 <= hafta <= AYARLAR["hafta_sayisi"] else None


def mezuniyet(no):
    akts, g = kazanilan_akts(no), gno(no)
    return {"akts": akts, "gerekenAkts": AYARLAR["mezuniyet_akts"], "gno": g, "gerekenGno": AYARLAR["mezuniyet_gno"],
            "kalan": max(0, AYARLAR["mezuniyet_akts"] - akts)}


def panel(no):
    """Arayüzün tek istekte aldığı bütün veri."""
    o, kayit, gun = OGRENCILER[no], depo.oku(no), veri.bugun()
    dolu_randevu = {r["zaman"] for r in kayit["randevular"]}
    return {
        "simdi": veri.simdi().isoformat(), "hafta": hafta_no(gun), "kalici": depo.kalici(),
        "ayarlar": {**AYARLAR, "harfler": HARFLER, "azamiAkts": azami_akts(no)},
        "profil": {"no": no, **{k: o[k] for k in ("ad", "bolum", "fakulte", "sinif", "yariyil", "danisman", "bakiye", "staj")},
                   "eposta": kayit["iletisim"].get("eposta", o["eposta"]),
                   "telefon": kayit["iletisim"].get("telefon", o["telefon"])},
        "gno": gno(no), "mezuniyet": mezuniyet(no), "dersler": guncel_dersler(no), "sinavlar": sinavlar(no),
        "gecmis": [{**d, "dno": ortalama(d["dersler"]),
                    "gno": ortalama(son_notlar(o["gecmis"][:i + 1]))} for i, d in enumerate(o["gecmis"])],
        "takvim": veri.AKADEMIK_TAKVIM, "harc": o["harc"],
        "duyurular": [{**d, "okundu": d["id"] in kayit["okunan"]} for d in veri.DUYURULAR],
        "katalog": katalog(no), "secim": kayit["secim"],
        "belgeTurleri": [{"tur": k, **v} for k, v in BELGELER.items()], "belgeler": kayit["belgeler"],
        "menu": [{"tarih": g.isoformat(), "yemekler": veri.menu(g), "rezerve": g.isoformat() in kayit["rezervasyonlar"],
                  "gecmis": g < gun} for g in veri.menu_haftasi(gun)],
        "mesajlar": kayit["mesajlar"], "randevular": kayit["randevular"],
        "randevuSaatleri": [s for s in veri.randevu_saatleri(gun) if s not in dolu_randevu],
        "bilgi": veri.BILGI,
    }


# ---------- İşlemler ----------

def _metin(deger, ad, en_fazla):
    if not isinstance(deger, str) or not deger.strip():
        raise IslemHatasi(f"{ad} boş bırakılamaz.")
    if len(deger) > en_fazla:
        raise IslemHatasi(f"{ad} en fazla {en_fazla} karakter olabilir.")
    return deger.strip()


def belge_talep(no, istek):
    tur = istek.get("tur")
    if tur not in BELGELER:
        raise IslemHatasi("Böyle bir belge türü yok.")

    def isle(k):
        if any(b["tur"] == tur and b["durum"] == "Hazırlanıyor" for b in k["belgeler"]):
            raise IslemHatasi(f"{BELGELER[tur]['ad']} için zaten bekleyen bir talebiniz var.")
        talep = {"id": secrets.token_hex(3).upper(), "tur": tur, "ad": BELGELER[tur]["ad"],
                 "tarih": veri.bugun().isoformat(), "durum": "Hazırlanıyor"}
        k["belgeler"] = [talep] + k["belgeler"][:49]
        return f"{talep['ad']} talebiniz alındı (takip no: {talep['id']}). Tahmini süre: {BELGELER[tur]['sure']}."
    return depo.guncelle(no, isle)


def belge_iptal(no, istek):
    def isle(k):
        kalan = [b for b in k["belgeler"] if b["id"] != istek.get("id")]
        if len(kalan) == len(k["belgeler"]):
            raise IslemHatasi("Talep bulunamadı.")
        k["belgeler"] = kalan
        return "Belge talebiniz iptal edildi."
    return depo.guncelle(no, isle)


def ders_secimi(no, istek):
    """Ön seçimi doğrular ve kaydeder; gonder=True ise danışman onayına iletir."""
    kodlar = istek.get("dersler")
    if not isinstance(kodlar, list) or not all(isinstance(k, str) for k in kodlar):
        raise IslemHatasi("Ders listesi geçersiz.")
    kodlar = list(dict.fromkeys(kodlar))
    dersler = {d["kod"]: d for d in katalog(no)}
    for kod in kodlar:
        if kod not in dersler:
            raise IslemHatasi(f"{kod[:12]} bu dönem size açık değil.")
        if dersler[kod]["doluMu"]:
            raise IslemHatasi(f"{dersler[kod]['ad']} dersinin kontenjanı dolu.")
    for i, a in enumerate(kodlar):
        for b in kodlar[i + 1:]:
            if cakisiyor(dersler[a], dersler[b]):
                raise IslemHatasi(f"{dersler[a]['ad']} ile {dersler[b]['ad']} aynı saatte; ikisini birden seçemezsiniz.")
    toplam, sinir = sum(dersler[k]["akts"] for k in kodlar), azami_akts(no)
    if toplam > sinir:
        raise IslemHatasi(f"Toplam {toplam} AKTS oluyor; en fazla {sinir} AKTS seçebilirsiniz.")
    gonder = istek.get("gonder") is True
    if gonder and not kodlar:
        raise IslemHatasi("Onaya göndermek için en az bir ders seçin.")

    def isle(k):
        if k["secim"]["durum"] == "onayda":
            raise IslemHatasi("Seçiminiz danışman onayında. Değiştirmek için önce geri çekin.")
        k["secim"] = {"dersler": kodlar, "durum": "onayda" if gonder else "taslak"}
        return f"{len(kodlar)} ders ({toplam} AKTS) " + ("danışman onayına gönderildi." if gonder else "taslak olarak kaydedildi.")
    return depo.guncelle(no, isle)


def secim_geri_cek(no, istek):
    def isle(k):
        k["secim"]["durum"] = "taslak"
        return "Ders seçiminiz geri çekildi, yeniden düzenleyebilirsiniz."
    return depo.guncelle(no, isle)


def mesaj_gonder(no, istek):
    konu, metin = _metin(istek.get("konu"), "Konu", 100), _metin(istek.get("metin"), "Mesaj", 1000)

    def isle(k):
        k["mesajlar"] = [{"konu": konu, "metin": metin, "tarih": veri.simdi().isoformat()[:16]}] + k["mesajlar"][:49]
        return f"Mesajınız {OGRENCILER[no]['danisman']} için kaydedildi."
    return depo.guncelle(no, isle)


def randevu_al(no, istek):
    zaman = istek.get("zaman")
    if zaman not in veri.randevu_saatleri(veri.bugun()):
        raise IslemHatasi("Bu görüşme saati uygun değil.")

    def isle(k):
        bugun = veri.bugun().isoformat()
        k["randevular"] = [r for r in k["randevular"] if r["zaman"] >= bugun]
        if k["randevular"]:
            raise IslemHatasi("Zaten bekleyen bir randevunuz var. Yenisi için önce onu iptal edin.")
        k["randevular"] = [{"zaman": zaman}]
        return f"Randevunuz alındı: {veri.tarih_yaz(zaman[:10], True)}, saat {zaman[11:]}."
    return depo.guncelle(no, isle)


def randevu_iptal(no, istek):
    def isle(k):
        if not k["randevular"]:
            raise IslemHatasi("İptal edilecek randevunuz yok.")
        k["randevular"] = []
        return "Randevunuz iptal edildi."
    return depo.guncelle(no, isle)


def yemek_rezervasyon(no, istek):
    uygun = {g.isoformat() for g in veri.menu_haftasi(veri.bugun()) if g >= veri.bugun()}
    tarih = istek.get("tarih")
    if tarih not in uygun:
        raise IslemHatasi("Bu gün için rezervasyon yapılamaz.")
    ekle = istek.get("ekle") is not False

    def isle(k):
        gunler = set(k["rezervasyonlar"]) & uygun
        gunler.add(tarih) if ekle else gunler.discard(tarih)
        k["rezervasyonlar"] = sorted(gunler)
        return f"{veri.tarih_yaz(tarih, True)} yemeği " + ("ayrıldı." if ekle else "için rezervasyon kaldırıldı.")
    return depo.guncelle(no, isle)


def iletisim_guncelle(no, istek):
    eposta, telefon = _metin(istek.get("eposta"), "E-posta", 120), _metin(istek.get("telefon"), "Telefon", 20)
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", eposta):
        raise IslemHatasi("E-posta adresi geçerli görünmüyor.")
    if not re.fullmatch(r"\+?[\d ()-]+", telefon) or not 10 <= len(re.sub(r"\D", "", telefon)) <= 13:
        raise IslemHatasi("Telefon numarası geçerli görünmüyor.")

    def isle(k):
        k["iletisim"] = {"eposta": eposta, "telefon": telefon}
        return "İletişim bilgileriniz güncellendi."
    return depo.guncelle(no, isle)


def duyurulari_oku(no, istek):
    def isle(k):
        k["okunan"] = [d["id"] for d in veri.DUYURULAR]
        return "Duyurular okundu olarak işaretlendi."
    return depo.guncelle(no, isle)


ISLEMLER = {
    "belge_talep": belge_talep, "belge_iptal": belge_iptal, "ders_secimi": ders_secimi,
    "secim_geri_cek": secim_geri_cek, "mesaj_gonder": mesaj_gonder, "randevu_al": randevu_al,
    "randevu_iptal": randevu_iptal, "yemek_rezervasyon": yemek_rezervasyon,
    "iletisim_guncelle": iletisim_guncelle, "duyurulari_oku": duyurulari_oku,
}


def yaklasan_dersler(no, an, gun_sayisi=7):
    """Şu andan sonra başlayacak dersler, en yakın önce."""
    son_gun = date.fromisoformat(AYARLAR["ders_baslangic"]) + timedelta(days=AYARLAR["hafta_sayisi"] * 7 - 3)
    liste = []
    for i in range(gun_sayisi):
        g = an.date() + timedelta(days=i)
        if g > son_gun:
            break
        for d in guncel_dersler(no):
            if d["gun"] == g.weekday() and (i or d["bas"] > an.strftime("%H:%M")):
                liste.append((g, d))
    return liste
