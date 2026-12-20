"""python -m unittest discover -s testler   (yapay zekâ testleri için: pip install "anthropic[bedrock]")"""
import importlib.util
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

os.environ["OBS_SIMDI"] = "2026-12-21T08:30:00"  # Pazartesi
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(KOK, "lambda"), os.path.join(KOK, "testler")]

import asistan  # noqa: E402
import depo  # noqa: E402
from deneme_ogrencileri import DENEME_BAHAR, DENEME_GUZ, DENEME_OGRENCILERI, DENEME_SINAVLAR  # noqa: E402
import kimlik  # noqa: E402
import obs  # noqa: E402
import veri  # noqa: E402
import yapayzeka  # noqa: E402
from lambda_function import lambda_handler  # noqa: E402

OGRENCI, MERT = "202412345", "202612345"  # yalnızca testlerdeki deneme öğrencileri
GERCEK = dict(veri.OGRENCILER)
DERS_LISTESI = {  # öğrencinin OBS ekranındaki liste
    "BBT-3201": "Yüksek Başarımlı Hesaplama Donanımları", "BBT-3203": "Bulut Bilişim Mimarileri",
    "BBT-3207": "Bulut Bilişimde API Tasarımı ve Kullanımı", "BBT-3209": "Bulut Bilişim Güvenliği",
    "BBT-3211": "Yapay Zeka ve Makine Öğrenmesi", "BBT-3215": "Veri Yapıları", "BBT-3221": "Mesleki Yabancı Dil (İngilizce)",
    "MYO-3003": "Bitirme Projesi", "UOS-8014": "Teknoloji ve Toplum: Yapay Zeka Çağında Etik ve Sosyal Dönüşüm"}


def cagir(govde, yontem="POST"):
    y = lambda_handler({"requestContext": {"http": {"method": yontem, "path": "/"}},
                        "body": govde if isinstance(govde, str) else json.dumps(govde)}, None)
    return y["statusCode"], json.loads(y["body"]) if y["body"].startswith("{") else y["body"]


class Temel(unittest.TestCase):
    def setUp(self):
        for gercek, deneme in ((veri.OGRENCILER, DENEME_OGRENCILERI), (veri.GUZ, DENEME_GUZ), (veri.BAHAR, DENEME_BAHAR),
                               (veri.SINAVLAR, DENEME_SINAVLAR)):
            y = mock.patch.dict(gercek, deneme)
            y.start()
            self.addCleanup(y.stop)
        depo._bellek.clear()
        kimlik._hatalar.clear()
        self.a = kimlik.anahtar_uret(OGRENCI)

    def islem(self, ad, **k):
        return cagir({"islem": ad, "anahtar": k.pop("anahtar", self.a), **k})

    def sor(self, mesaj, no=OGRENCI, baglam=None):
        return asistan.yanitla(no, mesaj, baglam)


class Kimlik(Temel):
    def test_serbest_giris(self):
        with mock.patch.object(veri, "SERBEST_GIRIS", True):
            for no in ("123", "deneme", "öğrenci-1"):
                kod, y = cagir({"islem": "giris", "no": f" {no} ", "sifre": "x"})
                self.assertEqual((kod, y["veri"]["profil"]["no"], y["veri"]["profil"]["ad"]), (200, no, "Misafir Öğrenci"))
                self.assertEqual(self.islem("sohbet", anahtar=y["anahtar"], message="Not ortalamam kaç?")[0], 200)
            self.assertEqual(cagir({"islem": "giris", "no": MERT, "sifre": "x"})[1]["veri"]["profil"]["ad"], "Deneme İki")
            for no, sifre in (("", "x"), ("  ", "x"), ("1", "")):
                self.assertEqual(cagir({"islem": "giris", "no": no, "sifre": sifre})[0], 401)
            # Her numaranın kaydı ayrıdır ve girişsiz kişisel veri yine verilmez.
            a, b = kimlik.anahtar_uret("111"), kimlik.anahtar_uret("222")
            self.assertEqual(self.islem("mesaj_gonder", anahtar=a, konu="K", metin="M")[0], 200)
            self.assertEqual(len(self.islem("veri", anahtar=a)[1]["veri"]["mesajlar"]), 1)
            self.assertEqual(self.islem("veri", anahtar=b)[1]["veri"]["mesajlar"], [])
            self.assertEqual(cagir({"islem": "veri"})[0], 401)

    def test_giris_ve_kilit(self):
        with mock.patch.object(veri, "SERBEST_GIRIS", False), \
                mock.patch.dict(kimlik._HESAPLAR, {OGRENCI: kimlik.ozet_uret("dogru-sifre")}):
            self.assertEqual(cagir({"islem": "giris", "no": "123", "sifre": "x"})[0], 401)
            self.assertRaises(KeyError, lambda: veri.OGRENCILER["123"])
            kod, y = cagir({"islem": "giris", "no": OGRENCI, "sifre": "dogru-sifre"})
            self.assertEqual((kod, y["veri"]["profil"]["ad"]), (200, "Deneme Bir"))
            for _ in range(5):
                self.assertEqual(cagir({"islem": "giris", "no": OGRENCI, "sifre": "yanlis"})[0], 401)
            kod, y = cagir({"islem": "giris", "no": OGRENCI, "sifre": "dogru-sifre"})
            self.assertEqual(kod, 401)
            self.assertIn("5 dakika", y["hata"])

    def test_gecersiz_anahtarlar(self):
        govde, imza = self.a.split(".")
        sahte = kimlik._b64(json.dumps({"no": MERT, "son": 9999999999}).encode())
        for a in (None, "", "x", "x.y", "é.é", 5, f"{sahte}.{imza}", kimlik.anahtar_uret(OGRENCI, -1)):
            self.assertEqual(self.islem("veri", anahtar=a)[0], 401, a)

    def test_ogrenci_baskasinin_verisini_goremez(self):
        self.islem("belge_talep", tur="transkript", no=MERT)
        self.assertEqual(depo.oku(MERT)["belgeler"], [])
        self.assertEqual(self.islem("veri", no=MERT)[1]["veri"]["profil"]["no"], OGRENCI)


class Ogrenciler(unittest.TestCase):
    def test_kayitli_hesaplar(self):
        self.assertEqual([o["ad"] for o in GERCEK.values()], ["Örnek Öğrenci Bir", "Örnek Öğrenci İki"])
        self.assertEqual(set(kimlik._HESAPLAR), set(GERCEK))
        for no, o in GERCEK.items():
            y = cagir({"islem": "giris", "no": no, "sifre": "x"})[1]
            self.assertEqual((y["veri"]["profil"]["ad"], y["veri"]["profil"]["no"]), (o["ad"], no))
            d = y["veri"]["dersler"]
            self.assertFalse([1 for i, a in enumerate(d) for b in d[i + 1:] if obs.cakisiyor(a, b)])
            self.assertEqual(sum(x["akts"] for x in d), 30)
            self.assertEqual(len(y["veri"]["katalog"]), 8)
            self.assertEqual(y["veri"]["profil"]["bolum"], "Bulut Bilişim Operatörlüğü")
            self.assertEqual({x["kod"]: x["ad"] for x in d}, DERS_LISTESI)
            self.assertEqual([y["veri"]["mezuniyet"][k] for k in ("akts", "gerekenAkts", "kalan")], [60, 120, 60])
            for kod, ad in DERS_LISTESI.items():
                for soru in (f"{ad} dersi hangi gün", f"{kod} hangi sınıfta", f"{kod.lower().replace('-', ' ')} ne zaman"):
                    self.assertEqual(asistan.yanitla(no, soru)["baglam"]["ders"], kod, soru)
                for soru in (f"{ad} vize notum kaç", f"{ad} finalden kaç almalıyım", f"{ad} devamsızlığım", f"{ad} final sınavı ne zaman"):
                    s = asistan.yanitla(no, soru)
                    self.assertIn(ad, json.dumps(s, ensure_ascii=False), soru)
            for ifadeler in asistan.NIYETLER.values():
                self.assertTrue(json.dumps(asistan.yanitla(no, ifadeler[0][0])))

    def test_ders_adlari_gunluk_dille(self):
        for soru, kod in {"mimari dersi ne zaman": "BBT-3203", "api dersi nerede": "BBT-3207", "güvenlik notum kaç": "BBT-3209",
                          "yapay zeka dersi ne zaman": "BBT-3211", "makine öğrenmesi vizem": "BBT-3211", "etik dersi ne zaman": "UOS-8014",
                          "ingilizce notum": "BBT-3221", "bitirme projem ne zaman": "MYO-3003", "proje dersi hangi gün": "MYO-3003",
                          "veri yapılarından kaç aldım": "BBT-3215", "donanım dersi": "BBT-3201", "3203 notum": "BBT-3203",
                          "notlarımı verir misin": None, "bugün ne yapayım": None, "en yüksek notum": None, "toplam kaç akts": None,
                          "bulut bilişim notlarım": None}.items():
            self.assertEqual(asistan.ders_bul(soru, next(iter(GERCEK.values()))["guncel"]), kod, soru)

    def test_her_ders_tamam(self):
        with open(os.path.join(KOK, "arayuz.html"), encoding="utf-8") as f:
            arayuz = f.read()
        self.assertEqual(set(veri.GUZ), set(veri.SINAVLAR))
        for kod in [*veri.GUZ, *(k for d in veri.BAHAR.values() for k in d)]:
            self.assertIn(f"'{kod}':", arayuz)


class Hesap(Temel):
    def test_gno_tekrar_dersi_bir_kez_sayar(self):
        # 119 AKTS değil: MAT102 iki kez alındı, yalnızca CC sayılır.
        dersler = obs.son_notlar(veri.OGRENCILER[OGRENCI]["gecmis"])
        self.assertEqual([d["harf"] for d in dersler if d["kod"] == "MAT102"], ["CC"])
        elle = sum(d["akts"] * obs.KATSAYI[d["harf"]] for d in dersler) / sum(d["akts"] for d in dersler)
        self.assertAlmostEqual(obs.gno(OGRENCI), elle, delta=0.006)
        self.assertIsNone(obs.gno(MERT))

    def test_gereken_final(self):
        self.assertEqual(obs.gereken_final(41), 56)      # (50 - 16,4) / 0,6 = 56
        self.assertEqual(obs.gereken_final(90), 50)      # final alt sınırı
        self.assertIsNone(obs.gereken_final(41, "AA"))   # 100'ü aşar
        for v in range(101):
            for h in ("DD", "CC", "BB", "AA"):
                n = obs.gereken_final(v, h)
                puan = lambda f: round(0.4 * v + 0.6 * f, 6)
                if n is None:
                    self.assertLess(puan(100), obs.ALT_SINIR[h])
                else:
                    self.assertGreaterEqual(puan(n), obs.ALT_SINIR[h])
                    self.assertTrue(n == 50 or puan(n - 1) < obs.ALT_SINIR[h])

    def test_panel_iki_ogrenci(self):
        for no in (OGRENCI, MERT):
            json.dumps(obs.panel(no))

    def test_ornek_program_cakismiyor(self):
        for no in (OGRENCI, MERT):
            d = obs.guncel_dersler(no)
            self.assertFalse([(a["kod"], b["kod"]) for i, a in enumerate(d) for b in d[i + 1:] if obs.cakisiyor(a, b)])
            self.assertEqual(sum(x["akts"] for x in d), 30)


class Islemler(Temel):
    def test_belge(self):
        kod, y = self.islem("belge_talep", tur="transkript")
        self.assertEqual((kod, len(y["veri"]["belgeler"])), (200, 1))
        self.assertEqual(self.islem("belge_talep", tur="transkript")[0], 409)
        self.assertEqual(self.islem("belge_talep", tur="yok")[0], 409)
        self.assertEqual(self.islem("belge_iptal", id=y["veri"]["belgeler"][0]["id"])[1]["veri"]["belgeler"], [])

    def test_ders_secimi(self):
        hata = lambda *d: self.islem("ders_secimi", dersler=list(d))[1].get("hata", "")
        self.assertIn("aynı saatte", hata("BLM306", "BLM308"))
        self.assertIn("kontenjan", hata("BLM314"))
        self.assertIn("açık değil", hata("BLM102"))
        self.assertIn("AKTS", hata("BLM302", "BLM304", "BLM306", "BLM310", "BLM312", "BLM316"))
        self.assertEqual(self.islem("ders_secimi", dersler="BLM302")[0], 409)
        kod, y = self.islem("ders_secimi", dersler=["BLM302", "BLM304"], gonder=True)
        self.assertEqual(y["veri"]["secim"], {"dersler": ["BLM302", "BLM304"], "durum": "onayda"})
        self.assertIn("onayında", hata("BLM302"))
        self.islem("secim_geri_cek")
        self.assertEqual(hata("BLM302"), "")

    def test_randevu_mesaj_yemek_iletisim(self):
        z = veri.randevu_saatleri(veri.bugun())
        self.assertEqual(self.islem("randevu_al", zaman=z[0])[0], 200)
        self.assertEqual(self.islem("randevu_al", zaman=z[1])[0], 409)
        self.assertEqual(self.islem("randevu_iptal")[0], 200)
        self.assertEqual(self.islem("randevu_al", zaman="2026-12-27 10:00")[0], 409)
        self.assertEqual(self.islem("mesaj_gonder", konu="K", metin=" ")[0], 409)
        self.assertEqual(self.islem("mesaj_gonder", konu="K", metin="Merhaba")[0], 200)
        self.assertTrue(self.islem("yemek_rezervasyon", tarih="2026-12-22")[1]["veri"]["menu"][1]["rezerve"])
        self.assertEqual(self.islem("yemek_rezervasyon", tarih="2026-12-18")[0], 409)
        self.assertEqual(self.islem("iletisim_guncelle", eposta="a", telefon="05000000000")[0], 409)
        self.assertEqual(self.islem("iletisim_guncelle", eposta="a@b.co", telefon="0500 000 00 00")[0], 200)

    def test_bozuk_istekler(self):
        for g in ("{", "[]", "5", "null"):
            self.assertEqual(cagir(g)[0], 400, g)
        self.assertEqual(self.islem("__class__")[0], 400)
        self.assertEqual(cagir({"message": "x" * 40000})[0], 400)
        self.assertEqual(cagir("", "OPTIONS")[0], 204)


class Sohbet(Temel):
    def test_eski_istemci_bicimi(self):
        kod, y = cagir({"message": "📅 Sınav takvimi ne zaman?"})
        self.assertEqual(kod, 200)
        for parca in ("16 Kasım - 24 Kasım", "4 Ocak - 15 Ocak", "25 Ocak - 30 Ocak"):
            self.assertIn(parca, y["reply"])
        self.assertIn("11:30 - 14:00", cagir({"message": "🍽️ Yemekhane saatleri"})[1]["reply"])
        self.assertIn("08:00 - 22:00", cagir({"message": "kütüphane"})[1]["reply"])
        self.assertIn("e-Devlet", cagir({"message": "öğrenci belgesi"})[1]["reply"])
        self.assertIn("danışman onayı", cagir({"message": "📚 Ders kaydı nasıl yapılır?"})[1]["reply"])

    def test_misafir_kisisel_bilgi_alamaz(self):
        for m in ("Notlarım", "ortalamam kaç", "danışmanım kim", "harç borcum var mı", "devamsızlığım", "belge taleplerim"):
            y = self.sor(m, no=None)
            self.assertIn("giriş", y["reply"], m)
            self.assertEqual(y["kartlar"], [])

    def test_niyetler(self):
        beklenen = {
            "Bugün hangi derslerim var?": "program", "sıradaki dersim nerede": "program", "ders programım": "program",
            "Notlarım": "notlar", "vize notum kaç": "notlar", "Ortalamam kaç?": "gno", "GNO'm kaç": "gno",
            "Finalden kaç almalıyım?": "hedef", "işletim sistemlerinden geçmek için kaç gerek": "hedef", "BB için kaç almalıyım?": "hedef",
            "Devamsızlığım ne durumda?": "devamsizlik", "devamszlık hakkım": "devamsizlik",
            "Sınav takvimi ne zaman?": "sinav", "Final sınavlarım ne zaman?": "sinav", "Bütünleme ne zaman?": "sinav",
            "Ders kaydı nasıl yapılır?": "kayit", "ders ekle sil ne zaman": "kayit", "bahar dönemi seçmeli dersler": "secim",
            "Transkript istiyorum": "belge", "Öğrenci belgesi istiyorum": "belge", "Belge taleplerim ne durumda?": "belge_durum",
            "Yemekte ne var?": "yemek", "Yarın yemekte ne var?": "yemek", "Kart bakiyem ne kadar?": "yemek",
            "harç borcum var mı": "harc", "Danışmanım kim?": "danisman", "Danışmanımdan randevu al": "danisman",
            "Son duyurular": "duyuru", "akademik takvim": "takvim", "dersler ne zaman bitiyor": "takvim",
            "Kütüphane saatleri": "kutuphane", "stajım ne durumda": "staj", "Mezuniyetime ne kaldı?": "mezuniyet",
            "şifremi unuttum": "sifre", "merhaba": "selam", "teşekkür ederim": "tesekkur", "neler yapabilirsin": "yardim",
            "bana şiir yaz": None, "hava nasıl": None, "asdf": None,
        }
        hatali = {m: asistan.niyet_bul(m) for m, n in beklenen.items() if asistan.niyet_bul(m)[0] != n}
        self.assertEqual(hatali, {})

    def test_tum_oneriler_anlasiliyor(self):
        hepsi = set(asistan.VARSAYILAN_ONERI + asistan.MISAFIR_ONERI + sum(asistan.ONERILER.values(), []))
        self.assertEqual([o for o in hepsi if self.sor(o).get("anlasilmadi")], [])

    def test_icerik(self):
        self.assertIn("Veritabanı", json.dumps(self.sor("Bugün hangi derslerim var?"), ensure_ascii=False))
        self.assertEqual(len(self.sor("Yarın derslerim")["kartlar"][0]["ogeler"]), 2)
        self.assertIn("41", self.sor("işletim sistemleri vize notum kaç")["reply"])
        self.assertIn("56", json.dumps(self.sor("işletim sistemleri finalinden kaç almalıyım")))
        self.assertIn("henüz açıklanmadı", self.sor("web programlama notum")["reply"])
        self.assertIn("B-204", self.sor("veritabanı dersi hangi sınıfta")["reply"])
        self.assertIn("Web Programlama", self.sor("devamsızlık")["reply"])
        self.assertIn("oluşmadı", self.sor("ortalamam kaç", no=MERT)["reply"])
        self.assertIn("185,00", self.sor("kart bakiyem")["reply"])
        self.assertIn("kapalı", self.sor("cumartesi yemekte ne var")["reply"])

    def test_baglam(self):
        y = self.sor("Bugün hangi derslerim var?")
        y2 = self.sor("peki yarın?", baglam=y["baglam"])
        self.assertEqual(y2["baglam"]["niyet"], "program")
        self.assertIn("22 Aralık", y2["reply"])
        y3 = self.sor("ya veritabanı?", baglam=self.sor("notlarım")["baglam"])
        self.assertIn("72", y3["reply"])
        y4 = self.sor("peki BB?", baglam=self.sor("işletim sistemleri finalden kaç almalıyım")["baglam"])
        self.assertEqual([o["baslik"] for o in y4["kartlar"][0]["ogeler"]], ["İşletim Sistemleri"])
        for bozuk in ("x", 5, [], {"niyet": "__init__"}, {"niyet": ["a"]}, {"niyet": "hedef", "ders": "YOK"}, {"niyet": "hedef", "ders": []}):
            for no in (OGRENCI, None):
                self.sor("peki BB?", no=no, baglam=bozuk)

    def test_dugmeler_gecerli_islem(self):
        for m in ("transkript istiyorum", "danışmanımdan randevu al", "yemekte ne var", "danışmanıma mesaj: Merhaba hocam"):
            e = next(e for e in self.sor(m)["eylemler"] if "islem" in e)
            self.assertEqual(self.islem(e["islem"], **e["veri"])[0], 200, m)

    def test_butun_konular_iki_ogrencide_calisir(self):
        for no in (OGRENCI, MERT):
            for niyet, ifadeler in asistan.NIYETLER.items():
                y = self.sor(ifadeler[0][0], no=no)
                json.dumps(y)
                self.assertTrue(y["reply"], niyet)


class SahteBedrock(BaseHTTPRequestHandler):
    istekler, yanitlar, kod = [], [], 200

    def do_POST(self):
        govde = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SahteBedrock.istekler.append(govde)
        v = json.dumps(SahteBedrock.yanitlar.pop(0) if SahteBedrock.yanitlar else {"type": "error", "error": {"type": "x", "message": "x"}}).encode()
        self.send_response(SahteBedrock.kod)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(v)))
        self.end_headers()
        self.wfile.write(v)

    def log_message(self, *a):
        pass


def _mesaj(icerik, neden):
    return {"id": "m", "type": "message", "role": "assistant", "model": "x", "content": icerik, "stop_reason": neden,
            "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}


@unittest.skipUnless(importlib.util.find_spec("anthropic"), "anthropic kurulu değil")
class YapayZeka(Temel):
    @classmethod
    def setUpClass(cls):
        from anthropic import AnthropicBedrockMantle
        cls.sunucu = HTTPServer(("127.0.0.1", 0), SahteBedrock)
        threading.Thread(target=cls.sunucu.serve_forever, daemon=True).start()
        cls.istemci = AnthropicBedrockMantle(aws_region="eu-north-1", aws_access_key="a", aws_secret_key="b",
                                             base_url=f"http://127.0.0.1:{cls.sunucu.server_port}/anthropic")

    @classmethod
    def tearDownClass(cls):
        cls.sunucu.shutdown()
        cls.sunucu.server_close()

    def setUp(self):
        super().setUp()
        SahteBedrock.istekler, SahteBedrock.yanitlar, SahteBedrock.kod = [], [], 200
        for y in (mock.patch.dict(os.environ, {"OBS_YAPAY_ZEKA": "acik"}), mock.patch.object(yapayzeka, "_istemci", self.istemci)):
            y.start()
            self.addCleanup(y.stop)

    def test_arac_dongusu_ve_onay_dugmesi(self):
        SahteBedrock.yanitlar = [
            _mesaj([{"type": "tool_use", "id": "t1", "name": "ogrenci_kaydi", "input": {"bolum": "dersler"}},
                    {"type": "tool_use", "id": "t2", "name": "islem_oner", "input": {"islem": "belge_talep", "deger": "transkript"}}], "tool_use"),
            _mesaj([{"type": "text", "text": "Plan hazır."}], "end_turn")]
        y = asistan.yanitla(OGRENCI, "bana bir çalışma planı önerir misin", None,
                            [{"rol": "bot", "metin": "Merhaba"}, {"rol": "ogrenci", "metin": "selam"}, {"rol": "bot", "metin": "Buyurun"}])
        self.assertEqual((y["reply"], y["kaynak"]), ("Plan hazır.", "yapay_zeka"))
        self.assertEqual(y["eylemler"][0]["islem"], "belge_talep")
        self.assertEqual(depo.oku(OGRENCI)["belgeler"], [])  # model kendisi işlem yapmadı
        ilk, ikinci = SahteBedrock.istekler
        self.assertEqual([m["role"] for m in ilk["messages"]], ["user", "assistant", "user"])
        self.assertEqual(ilk["model"], "anthropic.claude-opus-5-5")
        self.assertIn("Veritabanı", json.dumps(ikinci["messages"][-1], ensure_ascii=False))

    def test_hata_red_ve_sinirda_kurala_doner(self):
        SahteBedrock.kod = 403
        self.assertEqual(self.sor("bana şiir yaz")["kaynak"], "kural")
        SahteBedrock.kod = 200
        SahteBedrock.yanitlar = [_mesaj([], "refusal")]
        self.assertEqual(self.sor("bana şiir yaz")["kaynak"], "kural")
        n = len(SahteBedrock.istekler)
        with mock.patch.object(yapayzeka, "GUNLUK_SINIR", 2):
            self.assertEqual(self.sor("bana şiir yaz")["kaynak"], "kural")
        self.assertIsNone(yapayzeka.yanitla(OGRENCI, "x", None, 3))  # kısa Lambda süresi
        self.assertEqual(self.sor("Notlarım")["kaynak"], "kural")  # net soru modele gitmez
        self.assertEqual(self.sor("bana şiir yaz", no=None)["kaynak"], "kural")  # misafir modele ulaşamaz
        self.assertEqual(len(SahteBedrock.istekler), n)


if __name__ == "__main__":
    unittest.main()
