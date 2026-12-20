"""Yalnızca testlerde kullanılan uydurma öğrenciler ve dersleri; pakete girmez."""
from veri import _D, _ders

# gun: 0 = Pazartesi ... 4 = Cuma
DENEME_GUZ = {
    "BLM101": _ders("Programlamaya Giriş", 6, 0, "09:00", "11:50", "Lab-1", "Dr. Öğr. Üyesi Selin Aras"),
    "MAT101": _ders("Matematik I", 6, 1, "09:00", "11:50", "A-101", "Prof. Dr. Kemal Yurt"),
    "FIZ101": _ders("Fizik I", 6, 2, "13:00", "15:50", "A-105", "Doç. Dr. Nihal Ocak"),
    "BLM103": _ders("Bilgisayar Mühendisliğine Giriş", 4, 3, "10:00", "11:50", "B-201", "Dr. Öğr. Üyesi Onur Tan"),
    "ING101": _ders("İngilizce I", 4, 3, "13:00", "14:50", "C-003", "Öğr. Gör. Derya Su"),
    "TDL101": _ders("Türk Dili I", 2, 4, "09:00", "10:50", "Uzaktan", "Öğr. Gör. Cem Ilgaz"),
    "ATA101": _ders("Atatürk İlkeleri ve İnkılap Tarihi I", 2, 4, "11:00", "12:50", "Uzaktan", "Öğr. Gör. Esra Polat"),
    "BLM201": _ders("Veri Yapıları", 6, 0, "13:00", "15:50", "B-201", "Dr. Öğr. Üyesi Selin Aras"),
    "BLM203": _ders("Sayısal Tasarım", 6, 1, "09:00", "11:50", "Lab-3", "Dr. Öğr. Üyesi Onur Tan"),
    "MAT201": _ders("Diferansiyel Denklemler", 5, 2, "09:00", "11:50", "A-102", "Prof. Dr. Kemal Yurt"),
    "SEC201": _ders("Girişimcilik", 5, 2, "13:00", "15:50", "C-101", "Öğr. Gör. Esra Polat", "Seçmeli"),
    "MAT203": _ders("Lineer Cebir", 5, 3, "13:00", "15:50", "A-101", "Prof. Dr. Kemal Yurt"),
    "ING201": _ders("Mesleki İngilizce I", 3, 4, "10:00", "11:50", "C-003", "Öğr. Gör. Derya Su"),
    "BLM301": _ders("Veritabanı Yönetim Sistemleri", 5, 0, "09:00", "11:50", "B-204", "Dr. Öğr. Üyesi Selin Aras"),
    "BLM321": _ders("Makine Öğrenmesine Giriş", 5, 1, "09:00", "11:50", "Lab-2", "Doç. Dr. Barış Ekin", "Seçmeli"),
    "BLM303": _ders("İşletim Sistemleri", 5, 1, "13:00", "15:50", "B-204", "Dr. Öğr. Üyesi Onur Tan"),
    "BLM305": _ders("Bilgisayar Ağları", 5, 2, "09:00", "11:50", "Lab-1", "Doç. Dr. Barış Ekin"),
    "BLM307": _ders("Yazılım Mühendisliği", 5, 3, "10:00", "12:50", "B-202", "Prof. Dr. Leyla Demirkan"),
    "BLM309": _ders("Web Programlama", 5, 4, "13:00", "15:50", "Lab-2", "Dr. Öğr. Üyesi Selin Aras"),
}

DENEME_BAHAR = {
    2: {
        "BLM102": _ders("Nesne Yönelimli Programlama", 6, 0, "09:00", "11:50", "Lab-1", "Dr. Öğr. Üyesi Selin Aras", dolu=41, onkosul="BLM101"),
        "MAT102": _ders("Matematik II", 6, 1, "09:00", "11:50", "A-101", "Prof. Dr. Kemal Yurt", dolu=52, onkosul="MAT101"),
        "FIZ102": _ders("Fizik II", 6, 2, "13:00", "15:50", "A-105", "Doç. Dr. Nihal Ocak", dolu=38),
        "BLM104": _ders("Ayrık Matematik", 4, 3, "10:00", "11:50", "B-201", "Dr. Öğr. Üyesi Onur Tan", dolu=44),
        "ING102": _ders("İngilizce II", 4, 3, "13:00", "14:50", "C-003", "Öğr. Gör. Derya Su", dolu=40),
        "TDL102": _ders("Türk Dili II", 2, 4, "09:00", "10:50", "Uzaktan", "Öğr. Gör. Cem Ilgaz", kont=200, dolu=120),
        "ATA102": _ders("Atatürk İlkeleri ve İnkılap Tarihi II", 2, 4, "11:00", "12:50", "Uzaktan", "Öğr. Gör. Esra Polat", kont=200, dolu=118),
    },
    6: {
        "BLM302": _ders("Algoritma Analizi", 6, 0, "09:00", "11:50", "B-204", "Prof. Dr. Leyla Demirkan", dolu=47),
        "BLM304": _ders("Mikroişlemciler", 6, 1, "13:00", "15:50", "Lab-3", "Dr. Öğr. Üyesi Onur Tan", dolu=39),
        "BLM306": _ders("Yapay Zekâ", 6, 2, "09:00", "11:50", "B-202", "Doç. Dr. Barış Ekin", dolu=51),
        "BLM308": _ders("Mobil Programlama", 6, 2, "10:00", "12:50", "Lab-2", "Dr. Öğr. Üyesi Selin Aras", "Seçmeli", 40, 28),
        "BLM310": _ders("Bilgi Güvenliği", 6, 3, "13:00", "15:50", "Lab-1", "Doç. Dr. Nihal Ocak", "Seçmeli", 40, 31),
        "BLM312": _ders("Bulut Bilişim", 6, 4, "09:00", "11:50", "Lab-2", "Doç. Dr. Barış Ekin", "Seçmeli", 40, 22),
        "BLM314": _ders("Görüntü İşleme", 6, 4, "13:00", "15:50", "Lab-3", "Dr. Öğr. Üyesi Onur Tan", "Seçmeli", 35, 35),
        "BLM316": _ders("Derin Öğrenme", 6, 0, "13:00", "15:50", "Lab-3", "Doç. Dr. Barış Ekin", "Seçmeli", 30, 12, "BLM321"),
    },
}

# kod: (vize tarihi, final tarihi, saat, salon)
DENEME_SINAVLAR = {
    "BLM101": ("2026-11-16", "2027-01-04", "10:00", "Lab-1"), "MAT101": ("2026-11-17", "2027-01-05", "10:00", "A-101"),
    "FIZ101": ("2026-11-18", "2027-01-07", "13:00", "A-105"), "BLM103": ("2026-11-19", "2027-01-08", "10:00", "B-201"),
    "ING101": ("2026-11-20", "2027-01-11", "13:00", "C-003"), "TDL101": ("2026-11-23", "2027-01-13", "09:30", "Çevrim içi"),
    "ATA101": ("2026-11-24", "2027-01-14", "09:30", "Çevrim içi"),
    "BLM201": ("2026-11-16", "2027-01-04", "13:00", "B-201"), "BLM203": ("2026-11-17", "2027-01-05", "10:00", "Lab-3"),
    "MAT201": ("2026-11-18", "2027-01-07", "10:00", "A-102"), "SEC201": ("2026-11-19", "2027-01-08", "13:00", "C-101"),
    "MAT203": ("2026-11-20", "2027-01-11", "13:00", "A-101"), "ING201": ("2026-11-23", "2027-01-13", "10:00", "C-003"),
    "BLM301": ("2026-11-16", "2027-01-04", "13:00", "B-204"), "BLM321": ("2026-11-17", "2027-01-05", "13:00", "Lab-2"),
    "BLM303": ("2026-11-18", "2027-01-07", "10:00", "B-204"), "BLM305": ("2026-11-19", "2027-01-08", "13:00", "Lab-1"),
    "BLM307": ("2026-11-20", "2027-01-11", "10:00", "B-202"), "BLM309": ("2026-11-23", "2027-01-13", "13:00", "Lab-2"),
}

DENEME_OGRENCILERI = {
    "202412345": {
        "ad": "Deneme Bir", "bolum": "Bilgisayar Mühendisliği", "fakulte": "Teknoloji Fakültesi",
        "sinif": 3, "yariyil": 5, "eposta": "202412345@ornek.edu.tr", "telefon": "0500 000 00 01",
        "danisman": "Doç. Dr. Barış Ekin", "bakiye": 185.0,
        "harc": [{"ad": "2026-2027 Güz katkı payı", "tutar": 0.0, "son": "2026-09-18", "durum": "Muaf (normal süre)"},
                 {"ad": "Öğrenci kimlik kartı yenileme", "tutar": 150.0, "son": "2026-12-31", "durum": "Bekliyor"}],
        "staj": [{"ad": "Staj I (20 iş günü)", "durum": "Tamamlandı"},
                 {"ad": "Staj II (20 iş günü)", "durum": "Başvuru bekleniyor"}],
        # kod: (vize, devamsızlık saati)
        "guncel": {"BLM301": (72, 3), "BLM321": (88, 0), "BLM303": (41, 9), "BLM305": (64, 6),
                   "BLM307": (79, 3), "BLM309": (None, 12)},
        "gecmis": [
            {"donem": "2024-2025 Güz", "dersler": [
                _D("BLM101", "Programlamaya Giriş", 6, "BB"), _D("MAT101", "Matematik I", 6, "CC"),
                _D("FIZ101", "Fizik I", 6, "CB"), _D("BLM103", "Bilgisayar Mühendisliğine Giriş", 4, "BA"),
                _D("ING101", "İngilizce I", 4, "AA"), _D("TDL101", "Türk Dili I", 2, "BA"),
                _D("ATA101", "Atatürk İlkeleri ve İnkılap Tarihi I", 2, "AA")]},
            {"donem": "2024-2025 Bahar", "dersler": [
                _D("BLM102", "Nesne Yönelimli Programlama", 6, "BB"), _D("MAT102", "Matematik II", 6, "FF"),
                _D("FIZ102", "Fizik II", 6, "CC"), _D("BLM104", "Ayrık Matematik", 4, "CB"),
                _D("ING102", "İngilizce II", 4, "BA"), _D("TDL102", "Türk Dili II", 2, "AA"),
                _D("ATA102", "Atatürk İlkeleri ve İnkılap Tarihi II", 2, "BA")]},
            {"donem": "2025-2026 Güz", "dersler": [
                _D("BLM201", "Veri Yapıları", 6, "BA"), _D("BLM203", "Sayısal Tasarım", 6, "CB"),
                _D("MAT201", "Diferansiyel Denklemler", 5, "CC"), _D("MAT203", "Lineer Cebir", 5, "BB"),
                _D("ING201", "Mesleki İngilizce I", 3, "BA"), _D("SEC201", "Girişimcilik", 5, "AA")]},
            {"donem": "2025-2026 Bahar", "dersler": [
                _D("BLM202", "Bilgisayar Mimarisi", 6, "BB"), _D("BLM204", "Olasılık ve İstatistik", 5, "CB"),
                _D("MAT102", "Matematik II", 6, "CC"), _D("BLM206", "Biçimsel Diller ve Otomata", 5, "BB"),
                _D("ING202", "Mesleki İngilizce II", 3, "AA"), _D("SEC202", "İletişim Becerileri", 5, "AA")]},
        ],
    },
    "202612345": {
        "ad": "Deneme İki", "bolum": "Bilgisayar Mühendisliği", "fakulte": "Teknoloji Fakültesi",
        "sinif": 1, "yariyil": 1, "eposta": "202612345@ornek.edu.tr", "telefon": "0500 000 00 02",
        "danisman": "Dr. Öğr. Üyesi Onur Tan", "bakiye": 60.0,
        "harc": [{"ad": "2026-2027 Güz katkı payı", "tutar": 0.0, "son": "2026-09-18", "durum": "Muaf (normal süre)"}],
        "staj": [{"ad": "Staj I (20 iş günü)", "durum": "4. yarıyıldan sonra yapılır"}],
        "guncel": {"BLM101": (81, 3), "MAT101": (38, 6), "FIZ101": (55, 3), "BLM103": (90, 0),
                   "ING101": (76, 4), "TDL101": (85, 0), "ATA101": (None, 0)},
        "gecmis": [],
    },
}
