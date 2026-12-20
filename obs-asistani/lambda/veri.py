"""OBS örnek verileri.

DİKKAT: Buradaki öğrenciler, öğretim elemanları, dersler, notlar, menü ve ücretler
ÖRNEKTİR. Gerçek kullanımda bu dosyanın yerini üniversitenin veri kaynağı almalıdır.
Sınav tarihleri, yemekhane, kütüphane ve belge bilgileri önceki chatbottan aynen taşındı.
"""
import os
from datetime import date, datetime, timedelta, timezone

TR_SAATI = timezone(timedelta(hours=3))
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def simdi():
    """Türkiye saati. OBS_SIMDI ortam değişkeni (ISO biçimi) testlerde saati sabitler."""
    sabit = os.environ.get("OBS_SIMDI")
    if sabit:
        return datetime.fromisoformat(sabit).replace(tzinfo=TR_SAATI)
    return datetime.now(TR_SAATI)


def bugun():
    return simdi().date()


def tarih_yaz(t, gunlu=False):
    if isinstance(t, str):
        t = date.fromisoformat(t)
    metin = f"{t.day} {AYLAR[t.month - 1]}"
    return f"{metin} {GUNLER[t.weekday()]}" if gunlu else metin


# Yönetmelikle karşılaştırılıp gerekirse buradan değiştirilecek kurallar (örnek değerler).
AYARLAR = {
    "donem": "2026-2027 Güz",
    "sonraki_donem": "2026-2027 Bahar",
    "ders_baslangic": "2026-09-21",
    "hafta_sayisi": 14,
    "vize_agirlik": 0.40,
    "final_agirlik": 0.60,
    "final_alt_sinir": 50,
    "devamsizlik_orani": 0.30,
    "azami_akts": 30,
    "azami_akts_yuksek": 36,      # GNO 3,00 ve üzeri için
    "yuksek_gno": 3.00,
    "mezuniyet_akts": 120,      # iki yıllık ön lisans
    "mezuniyet_gno": 2.00,
}

# (harf, katsayı, en düşük başarı puanı)
HARFLER = [("AA", 4.0, 90), ("BA", 3.5, 85), ("BB", 3.0, 80), ("CB", 2.5, 70),
           ("CC", 2.0, 60), ("DC", 1.5, 55), ("DD", 1.0, 50), ("FD", 0.5, 40), ("FF", 0.0, 0)]

AKADEMIK_TAKVIM = [
    {"bas": "2026-09-21", "bit": "2026-12-25", "ad": "Güz dönemi dersleri", "tur": "ders"},
    {"bas": "2026-11-16", "bit": "2026-11-24", "ad": "Vize sınavları", "tur": "sinav"},
    {"bas": "2027-01-04", "bit": "2027-01-15", "ad": "Final sınavları", "tur": "sinav"},
    {"bas": "2027-01-25", "bit": "2027-01-30", "ad": "Bütünleme sınavları", "tur": "sinav"},
    {"bas": "2027-02-08", "bit": "2027-02-12", "ad": "Bahar dönemi ders kayıtları", "tur": "kayit"},
    {"bas": "2027-02-15", "bit": "2027-02-19", "ad": "Ders ekle-sil haftası", "tur": "kayit"},
    {"bas": "2027-02-15", "bit": "2027-05-28", "ad": "Bahar dönemi dersleri", "tur": "ders"},
]

DUYURULAR = [
    {"id": "d4", "tarih": "2026-12-18", "baslik": "Final sınavları 4 Ocak'ta başlıyor",
     "metin": "Final sınavları 4 - 15 Ocak tarihleri arasında yapılacaktır. Sınav giriş belgenizi "
              "sınavdan 1 hafta önce OBS üzerinden alabilirsiniz.", "git": "sinavlar"},
    {"id": "d3", "tarih": "2026-12-14", "baslik": "Bahar dönemi ön ders seçimi açıldı",
     "metin": "Bahar dönemi için ders seçiminizi yapıp danışman onayına gönderebilirsiniz.", "git": "kayit"},
    {"id": "d2", "tarih": "2026-12-01", "baslik": "Vize notları açıklandı",
     "metin": "Açıklanan vize notlarınızı Notlar sayfasında görebilirsiniz.", "git": "notlar"},
    {"id": "d1", "tarih": "2026-11-02", "baslik": "Güz dönemi sınav takvimi yayımlandı",
     "metin": "2026-2027 güz dönemi vize, final ve bütünleme tarihleri belli oldu.", "git": "sinavlar"},
]

BELGELER = {
    "ogrenci_belgesi": {"ad": "Öğrenci belgesi", "aciklama": "Öğrenciliğinizin devam ettiğini gösterir.", "sure": "1 iş günü"},
    "transkript": {"ad": "Transkript", "aciklama": "Aldığınız tüm dersler, notlar ve ortalamalar.", "sure": "1 iş günü"},
    "disiplin": {"ad": "Disiplin durum belgesi", "aciklama": "Disiplin cezası durumunuzu gösterir.", "sure": "2 iş günü"},
    "askerlik": {"ad": "Askerlik durum belgesi", "aciklama": "Askerlik tecil işlemleri için.", "sure": "2 iş günü"},
    "staj_formu": {"ad": "Zorunlu staj formu", "aciklama": "İş yerine verilecek staj kabul formu.", "sure": "3 iş günü"},
    "sinav_giris": {"ad": "Sınav giriş belgesi", "aciklama": "Sınavdan 1 hafta önce hazırlanır.", "sure": "Aynı gün"},
}

BILGI = {
    "yemekhane": "Öğle yemeği servisi hafta içi 11:30 - 14:00 saatleri arasındadır. Kampüs kartınıza "
                 "online sistem üzerinden bakiye yükleyebilirsiniz.",
    "kutuphane": "Merkez Kütüphane hafta içi 08:00 - 22:00 saatleri arasında açıktır. Öğrenci kimliğinizle "
                 "15 gün süreyle en fazla 3 kitap ödünç alabilirsiniz.",
    "belge": "Barkodlu öğrenci belgenizi ve transkriptinizi e-Devlet kapısı üzerinden anında alabilirsiniz. "
             "Islak imzalı belge talepleri için Öğrenci İşleri 08:30 - 17:00 arası hizmet verir.",
    "ders_kaydi": "Ders ekle-sil işlemleri dönem başındaki ilk hafta içinde danışman onayıyla yapılır.",
    "sinav_giris": "Sınav giriş belgenizi sınavdan 1 hafta önce OBS üzerinden alabilirsiniz.",
}


def _ders(ad, akts, gun, bas, bit, yer, hoca, tip="Zorunlu", kont=60, dolu=0, onkosul=None):
    return {"ad": ad, "akts": akts, "gun": gun, "bas": bas, "bit": bit, "derslik": yer, "hoca": hoca,
            "tip": tip, "kontenjan": kont, "dolu": dolu, "onkosul": onkosul}


# Bu dönemin ders kodları ve adları öğrencinin OBS ders listesinden alındı.
# Saat, derslik, öğretim elemanı ve AKTS değerleri örnektir.
# gun: 0 = Pazartesi ... 4 = Cuma
GUZ = {
    "BBT-3201": _ders("Yüksek Başarımlı Hesaplama Donanımları", 4, 1, "09:00", "11:50", "Lab-3", "Dr. Öğr. Üyesi Onur Tan"),
    "BBT-3203": _ders("Bulut Bilişim Mimarileri", 4, 0, "09:00", "11:50", "Lab-2", "Doç. Dr. Barış Ekin"),
    "BBT-3207": _ders("Bulut Bilişimde API Tasarımı ve Kullanımı", 4, 2, "09:00", "11:50", "Lab-1", "Dr. Öğr. Üyesi Selin Aras"),
    "BBT-3209": _ders("Bulut Bilişim Güvenliği", 3, 2, "13:00", "15:50", "B-204", "Doç. Dr. Nihal Ocak"),
    "BBT-3211": _ders("Yapay Zeka ve Makine Öğrenmesi", 4, 1, "13:00", "15:50", "Lab-2", "Doç. Dr. Barış Ekin"),
    "BBT-3215": _ders("Veri Yapıları", 4, 3, "09:00", "11:50", "B-201", "Dr. Öğr. Üyesi Selin Aras"),
    "BBT-3221": _ders("Mesleki Yabancı Dil (İngilizce)", 2, 0, "13:00", "14:50", "C-003", "Öğr. Gör. Derya Su"),
    "MYO-3003": _ders("Bitirme Projesi", 3, 3, "13:00", "14:50", "Lab-1", "Doç. Dr. Barış Ekin"),
    "UOS-8014": _ders("Teknoloji ve Toplum: Yapay Zeka Çağında Etik ve Sosyal Dönüşüm", 2, 4, "10:00", "11:50", "Uzaktan",
                      "Öğr. Gör. Esra Polat", "Seçmeli"),
}

# Yarıyıl: açılan dersler (tümü örnek)
BAHAR = {
    4: {
        "BBT-3202": _ders("Bulut Sistem Yönetimi", 6, 0, "09:00", "11:50", "Lab-2", "Doç. Dr. Barış Ekin", dolu=43, onkosul="BBT-3203"),
        "BBT-3204": _ders("Konteyner Teknolojileri", 5, 1, "09:00", "11:50", "Lab-1", "Dr. Öğr. Üyesi Selin Aras", dolu=39),
        "BBT-3206": _ders("Büyük Veri Uygulamaları", 5, 2, "09:00", "11:50", "Lab-2", "Dr. Öğr. Üyesi Onur Tan", dolu=37),
        "BBT-3222": _ders("Mesleki Yabancı Dil II", 2, 4, "10:00", "11:50", "C-003", "Öğr. Gör. Derya Su", dolu=40),
        "BBT-3212": _ders("Derin Öğrenmeye Giriş", 4, 3, "09:00", "11:50", "Lab-3", "Doç. Dr. Barış Ekin", "Seçmeli", 40, 22, "BBT-3211"),
        "BBT-3214": _ders("Nesnelerin İnterneti", 4, 3, "10:00", "12:50", "Lab-1", "Dr. Öğr. Üyesi Onur Tan", "Seçmeli", 40, 31),
        "BBT-3216": _ders("Mobil Uygulama Geliştirme", 4, 1, "13:00", "15:50", "Lab-2", "Dr. Öğr. Üyesi Selin Aras", "Seçmeli", 30, 30),
        "UOS-8016": _ders("Girişimcilik", 4, 2, "13:00", "15:50", "C-101", "Öğr. Gör. Esra Polat", "Seçmeli", 40, 26),
    },
}

# kod: (vize tarihi, final tarihi, saat, salon)
SINAVLAR = {
    "BBT-3203": ("2026-11-16", "2027-01-04", "10:00", "Lab-2"), "BBT-3221": ("2026-11-16", "2027-01-04", "13:00", "C-003"),
    "BBT-3201": ("2026-11-17", "2027-01-05", "10:00", "Lab-3"), "BBT-3211": ("2026-11-18", "2027-01-07", "13:00", "Lab-2"),
    "BBT-3207": ("2026-11-19", "2027-01-08", "10:00", "Lab-1"), "BBT-3209": ("2026-11-20", "2027-01-11", "13:00", "B-204"),
    "BBT-3215": ("2026-11-23", "2027-01-12", "10:00", "B-201"), "MYO-3003": ("2026-11-23", "2027-01-13", "13:00", "Lab-1"),
    "UOS-8014": ("2026-11-24", "2027-01-14", "09:30", "Çevrim içi"),
}

_D = lambda kod, ad, akts, harf: {"kod": kod, "ad": ad, "akts": akts, "harf": harf}

# Önceki dönemlerin dersleri (tümü örnek): (dönem, [(kod, ad, AKTS), ...])
_ONCEKI = [
    ("2025-2026 Güz", [("BBT-1201", "Bulut Bilişime Giriş", 5), ("BBT-1203", "Programlama Temelleri", 5),
                       ("BBT-1205", "Bilgisayar Ağları", 5), ("BBT-1207", "İşletim Sistemleri", 5), ("MAT-1001", "Matematik", 4),
                       ("YDL-1001", "İngilizce I", 2), ("TDL-1001", "Türk Dili I", 2), ("ATA-1001", "Atatürk İlkeleri ve İnkılap Tarihi I", 2)]),
    ("2025-2026 Bahar", [("BBT-1202", "Linux Sistem Yönetimi", 5), ("BBT-1204", "Nesne Tabanlı Programlama", 5),
                         ("BBT-1206", "Veritabanı Yönetim Sistemleri", 5), ("BBT-1208", "Sanallaştırma Teknolojileri", 5),
                         ("BBT-1210", "Web Teknolojileri", 4), ("YDL-1002", "İngilizce II", 2), ("TDL-1002", "Türk Dili II", 2),
                         ("ATA-1002", "Atatürk İlkeleri ve İnkılap Tarihi II", 2)]),
]


def _gecmis(guz, bahar):
    """Harf notlarını _ONCEKI'deki derslerle sırayla eşler."""
    return [{"donem": donem, "dersler": [_D(*ders, harf) for ders, harf in zip(dersler, harfler.split(), strict=True)]}
            for (donem, dersler), harfler in zip(_ONCEKI, (guz, bahar))]


# Açıkken her numara ve şifre kabul edilir, kayıtlı olmayan numaralar isimsiz örnek sayfa görür.
# Gerçek öğrenci verisi bağlanmadan önce OBS_SERBEST_GIRIS=kapali yapılmalıdır.
SERBEST_GIRIS = os.environ.get("OBS_SERBEST_GIRIS", "acik") == "acik"


class _Ogrenciler(dict):
    def __missing__(self, no):
        if SERBEST_GIRIS and isinstance(no, str):
            return {**next(iter(self.values())), "ad": "Misafir Öğrenci", "eposta": "misafir@ornek.edu.tr"}
        raise KeyError(no)


OGRENCILER = _Ogrenciler({
    "2026000001": {
        "ad": "Örnek Öğrenci Bir", "bolum": "Bulut Bilişim Operatörlüğü", "fakulte": "Meslek Yüksekokulu",
        "sinif": 2, "yariyil": 3, "eposta": "2026000001@ornek.edu.tr", "telefon": "0500 000 00 01",
        "danisman": "Doç. Dr. Barış Ekin", "bakiye": 185.0,
        "harc": [{"ad": "2026-2027 Güz katkı payı", "tutar": 0.0, "son": "2026-09-18", "durum": "Muaf (normal süre)"},
                 {"ad": "Öğrenci kimlik kartı yenileme", "tutar": 150.0, "son": "2026-12-31", "durum": "Bekliyor"}],
        "staj": [{"ad": "Zorunlu staj (20 iş günü)", "durum": "Başvuru bekleniyor"}],
        # kod: (vize, devamsızlık saati)
        "guncel": {"BBT-3201": (71, 6), "BBT-3203": (84, 3), "BBT-3207": (78, 0), "BBT-3209": (62, 9), "BBT-3211": (80, 3),
                   "BBT-3215": (75, 3), "BBT-3221": (90, 2), "MYO-3003": (None, 2), "UOS-8014": (88, 0)},
        "gecmis": _gecmis("BA BB CB AA CB AA BA AA", "AA BB BA BA BB AA AA BA"),
    },
    "2026000002": {
        "ad": "Örnek Öğrenci İki", "bolum": "Bulut Bilişim Operatörlüğü", "fakulte": "Meslek Yüksekokulu",
        "sinif": 2, "yariyil": 3, "eposta": "2026000002@ornek.edu.tr", "telefon": "0500 000 00 02",
        "danisman": "Doç. Dr. Barış Ekin", "bakiye": 140.0,
        "harc": [{"ad": "2026-2027 Güz katkı payı", "tutar": 0.0, "son": "2026-09-18", "durum": "Muaf (normal süre)"}],
        "staj": [{"ad": "Zorunlu staj (20 iş günü)", "durum": "Başvuru bekleniyor"}],
        "guncel": {"BBT-3201": (82, 3), "BBT-3203": (76, 0), "BBT-3207": (69, 6), "BBT-3209": (74, 3), "BBT-3211": (85, 0),
                   "BBT-3215": (79, 0), "BBT-3221": (88, 0), "MYO-3003": (None, 0), "UOS-8014": (92, 2)},
        "gecmis": _gecmis("BB BA BA BB BA BA AA AA", "BA AA BA AA BB BA BA AA"),
    },
})

_MENULER = [
    ("Mercimek çorbası", "Orman kebabı", "Pirinç pilavı", "Cacık"),
    ("Ezogelin çorbası", "Tavuk sote", "Bulgur pilavı", "Ayran"),
    ("Yayla çorbası", "Kuru fasulye", "Pirinç pilavı", "Turşu"),
    ("Domates çorbası", "İzmir köfte", "Makarna", "Meyve"),
    ("Tarhana çorbası", "Fırın tavuk", "Patates püresi", "Sütlaç"),
    ("Şehriye çorbası", "Etli nohut", "Pirinç pilavı", "Yoğurt"),
    ("Brokoli çorbası", "Tas kebabı", "Erişte", "Mevsim salata"),
]


def menu(gun):
    """Verilen günün örnek menüsü; hafta sonu servis yoktur."""
    if gun.weekday() > 4:
        return None
    return list(_MENULER[gun.toordinal() % len(_MENULER)])


def menu_haftasi(gun):
    """İçinde bulunulan haftanın, hafta sonuysa gelecek haftanın iş günleri."""
    pzt = gun - timedelta(days=gun.weekday()) + timedelta(days=7 if gun.weekday() > 4 else 0)
    return [pzt + timedelta(days=i) for i in range(5)]


def randevu_saatleri(gun):
    """Danışmanın önümüzdeki iki haftadaki görüşme saatleri (Salı 10:00, Perşembe 14:00)."""
    saatler = []
    for i in range(1, 15):
        g = gun + timedelta(days=i)
        for hafta_gunu, liste in ((1, ("10:00", "10:20", "10:40")), (3, ("14:00", "14:20"))):
            if g.weekday() == hafta_gunu:
                saatler += [f"{g.isoformat()} {s}" for s in liste]
    return saatler
