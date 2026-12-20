"""İsteğe bağlı yapay zekâ: Amazon Bedrock üzerinde Claude.

Yalnızca OBS_YAPAY_ZEKA=acik ise ve pakette anthropic kitaplığı varsa çalışır; aksi durumda,
hata, zaman aşımı veya günlük sınırda None döner ve kural tabanlı yanıt kullanılır.
Model kayıtları yalnızca okuyabilir. Değişiklikler öğrencinin onaylayacağı düğme olarak önerilir.
"""
import json
import logging
import os
import time

import depo
import obs
import veri

MODEL = os.environ.get("OBS_MODEL", "anthropic.claude-opus-5-5")
GUNLUK_SINIR = int(os.environ.get("OBS_GUNLUK_SINIR", "40"))
EN_FAZLA_ADIM = 5

SISTEM = """Sen Isparta Uygulamalı Bilimler Üniversitesi (ISUBÜ) Öğrenci Bilgi Sistemi asistanısın.
Giriş yapmış öğrenciye derslerini, notlarını, sınavlarını ve öğrenci işlerini anlatırsın.

- Türkçe ve "siz" diliyle yaz. Öğrenci başka dilde yazarsa o dilde yanıtla.
- Öğrenciye veya üniversiteye ait her bilgiyi araçlardan al. Araçlarda olmayan bir bilgi sorulursa bilmediğini söyle ve Öğrenci İşleri'ne yönlendir.
- Yanıt küçük bir sohbet penceresinde düz metin olarak görünür: birkaç cümle yaz, Markdown kullanma, liste gerekirse satır başına "• " koy.
- Kayıtlarda değişiklik yapamazsın. Öğrenci bir işlem isterse islem_oner aracını çağır; öğrenci çıkan düğmeye basarsa işlem yapılır. İşlemi yapılmış gibi anlatma.
- Ders çalışma, plan ve üniversite hayatı sorularında yardımcı ol. Üniversiteyle ilgisi olmayan istekleri kibarca geri çevir."""

_istemci = None


def acik():
    return os.environ.get("OBS_YAPAY_ZEKA") == "acik"


def _istemci_al():
    global _istemci
    if _istemci is None:
        from anthropic import AnthropicBedrockMantle
        _istemci = AnthropicBedrockMantle(aws_region=os.environ.get("AWS_REGION", "eu-north-1"), max_retries=1)
    return _istemci


def _kota_kullan(no):
    gun = veri.bugun().isoformat()

    def isle(k):
        sayi = k["ai"].get("sayi", 0) if k["ai"].get("gun") == gun else 0
        if sayi >= GUNLUK_SINIR:
            return False
        k["ai"] = {"gun": gun, "sayi": sayi + 1}
        return True
    return depo.guncelle(no, isle)


def _mesajlar(gecmis, mesaj):
    """İstemciden gelen geçmişi doğrular; roller sırayla değişmeli ve kullanıcıyla başlamalıdır."""
    sonuc = []
    for m in (gecmis if isinstance(gecmis, list) else [])[-10:]:
        if not isinstance(m, dict) or not isinstance(m.get("metin"), str) or not m["metin"].strip():
            continue
        rol = "assistant" if m.get("rol") == "bot" else "user"
        if not sonuc and rol == "assistant":
            continue
        if sonuc and sonuc[-1]["role"] == rol:
            sonuc[-1]["content"] += "\n" + m["metin"][:1500]
        else:
            sonuc.append({"role": rol, "content": m["metin"][:1500]})
    if sonuc and sonuc[-1]["role"] == "user":
        sonuc.pop()
    return sonuc + [{"role": "user", "content": mesaj}]


def _araclar(no, eylemler):
    from anthropic import beta_tool
    yaz = lambda v: json.dumps(v, ensure_ascii=False)

    @beta_tool
    def ogrenci_kaydi(bolum: str) -> str:
        """Giriş yapmış öğrencinin kaydının bir bölümünü getirir.

        Args:
            bolum: Şunlardan biri: profil, dersler (program, vize, devamsızlık ve harf başına gereken final notu),
                sinavlar, gecmis (önceki dönem notları), mezuniyet, harc, belgeler, secim, mesajlar, randevular.
        """
        izinli = {"profil", "dersler", "sinavlar", "gecmis", "mezuniyet", "harc", "belgeler", "secim", "mesajlar", "randevular"}
        if bolum not in izinli:
            return "Geçersiz bölüm. Geçerli bölümler: " + ", ".join(sorted(izinli))
        p = obs.panel(no)
        return yaz({"bugun": p["simdi"][:16], "gun": veri.GUNLER[veri.bugun().weekday()], bolum: p[bolum]})

    @beta_tool
    def universite_bilgisi(konu: str) -> str:
        """Üniversitenin genel bilgilerini getirir.

        Args:
            konu: Şunlardan biri: takvim, duyurular, katalog (sonraki dönem açılan dersler), menu,
                belgeTurleri, bilgi (yemekhane, kütüphane, belge ve ders kaydı kuralları), ayarlar (not ve AKTS kuralları),
                randevuSaatleri (danışman görüşme saatleri).
        """
        izinli = {"takvim", "duyurular", "katalog", "menu", "belgeTurleri", "bilgi", "ayarlar", "randevuSaatleri"}
        if konu not in izinli:
            return "Geçersiz konu. Geçerli konular: " + ", ".join(sorted(izinli))
        return yaz({"bugun": veri.bugun().isoformat(), konu: obs.panel(no)[konu]})

    @beta_tool
    def islem_oner(islem: str, deger: str = "") -> str:
        """Öğrenciye, basarsa işlemi yapacak bir onay düğmesi gösterir. İşlemi kendisi yapmaz.

        Args:
            islem: belge_talep, randevu_al, yemek_rezervasyon veya mesaj_gonder.
            deger: belge_talep için belge türü kodu; randevu_al için randevuSaatleri içindeki saat;
                yemek_rezervasyon için YYYY-AA-GG tarihi; mesaj_gonder için danışmana iletilecek metin.
        """
        if islem == "belge_talep" and deger in veri.BELGELER:
            e = {"etiket": f"{veri.BELGELER[deger]['ad']} talep et", "veri": {"tur": deger}}
        elif islem == "randevu_al" and deger in veri.randevu_saatleri(veri.bugun()):
            e = {"etiket": f"Randevu: {veri.tarih_yaz(deger[:10], True)} {deger[11:]}", "veri": {"zaman": deger}}
        elif islem == "yemek_rezervasyon" and deger in [g.isoformat() for g in veri.menu_haftasi(veri.bugun())]:
            e = {"etiket": f"{veri.tarih_yaz(deger, True)} yemeğini ayır", "veri": {"tarih": deger, "ekle": True}}
        elif islem == "mesaj_gonder" and deger.strip():
            e = {"etiket": "Mesajı gönder", "onizleme": deger[:1000], "veri": {"konu": "Asistan üzerinden mesaj", "metin": deger[:1000]}}
        else:
            return "İşlem veya değer geçersiz; ilgili listeyi araçla alıp tekrar deneyin."
        eylemler.append({**e, "islem": islem})
        return "Onay düğmesi öğrenciye gösterilecek. İşlem henüz yapılmadı."

    return [ogrenci_kaydi, universite_bilgisi, islem_oner]


def yanitla(no, mesaj, gecmis=None, kalan_sure=None):
    """{"metin", "eylemler"} döner; yapay zekâ kullanılamıyorsa None."""
    if not acik():
        return None
    # Lambda süresi dolmadan kural tabanlı yanıta dönebilmek için pay bırakılır.
    son = time.monotonic() + (kalan_sure if kalan_sure is not None else 30) - 3
    if son - time.monotonic() < 4:
        logging.warning("Yapay zekâ atlandı: Lambda zaman aşımı çok kısa (30 sn önerilir).")
        return None
    try:
        import anthropic
    except ImportError:
        logging.warning("Yapay zekâ açık ama pakette anthropic yok: paketle.py --yapay-zeka ile paketleyin.")
        return None
    try:
        if not _kota_kullan(no):
            return None
        eylemler = []
        istemci = _istemci_al().with_options(timeout=son - time.monotonic(), max_retries=0)
        kosucu = istemci.beta.messages.tool_runner(
            model=MODEL, max_tokens=8000, system=SISTEM, output_config={"effort": "low"},
            tools=_araclar(no, eylemler), messages=_mesajlar(gecmis, mesaj), max_iterations=EN_FAZLA_ADIM)
        yanit = None
        for yanit in kosucu:
            if time.monotonic() > son:
                logging.warning("Yapay zekâ süresi doldu.")
                return None
        if yanit is None or yanit.stop_reason != "end_turn":
            logging.warning("Yapay zekâ yanıtı tamamlanmadı: %s", yanit and yanit.stop_reason)
            return None
        metin = "\n".join(b.text for b in yanit.content if b.type == "text").strip()
        return {"metin": metin, "eylemler": eylemler[:4]} if metin else None
    except anthropic.PermissionDeniedError:
        logging.error("Bedrock izni yok: role bedrock-mantle:CreateInference ekleyin, model erişimini açın.")
    except anthropic.RateLimitError:
        logging.warning("Bedrock istek sınırına ulaşıldı.")
    except anthropic.APIStatusError as h:
        logging.error("Bedrock hatası: %s", h.status_code)
    except anthropic.APIConnectionError:
        logging.error("Bedrock bağlantısı kurulamadı veya zaman aşımına uğradı.")
    except Exception:
        logging.exception("Yapay zekâ beklenmeyen hata verdi.")
    return None
