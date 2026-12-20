"""ISUBÜ OBS - AWS Lambda giriş noktası (Function URL).

GET  /            -> arayüz (arayuz.html)
POST {"message"}  -> sohbet (önceki chatbotla aynı biçim; girişsiz de genel soruları yanıtlar)
POST {"islem"}    -> giris, veri, sohbet ve obs.ISLEMLER içindeki öğrenci işlemleri
"""
import base64
import json
import logging
import os

import asistan
import kimlik
import obs

logging.getLogger().setLevel(logging.INFO)

KLASOR = os.path.dirname(os.path.abspath(__file__))
EN_BUYUK_ISTEK = 32_000
EN_UZUN_MESAJ = 1000

CORS = {
    "Access-Control-Allow-Origin": os.environ.get("OBS_IZINLI_KAYNAK", "*"),
    "Access-Control-Allow-Headers": "content-type",
    "Access-Control-Allow-Methods": "OPTIONS,POST",
}
GUVENLIK = {
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
    "Cache-Control": "no-cache",
}


def _json(kod, govde):
    return {"statusCode": kod, "headers": {**CORS, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"},
            "body": json.dumps(govde, ensure_ascii=False)}


def _sayfa():
    with open(os.path.join(KLASOR, "arayuz.html"), encoding="utf-8") as f:
        return {"statusCode": 200, "headers": {**GUVENLIK, "Content-Type": "text/html; charset=utf-8"}, "body": f.read()}


def _istek_coz(event):
    govde = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        govde = base64.b64decode(govde).decode("utf-8")
    if len(govde) > EN_BUYUK_ISTEK:
        raise ValueError("İstek çok büyük.")
    istek = json.loads(govde)
    if not isinstance(istek, dict):
        raise ValueError("İstek biçimi geçersiz.")
    return istek


def _sohbet(no, istek, context):
    mesaj = istek.get("message")
    if not isinstance(mesaj, str) or not mesaj.strip():
        return _json(200, {"reply": "Lütfen bir soru yazın."})
    if len(mesaj) > EN_UZUN_MESAJ:
        return _json(200, {"reply": f"Mesajınız çok uzun. Lütfen {EN_UZUN_MESAJ} karakteri geçmeyin."})
    kalan = context.get_remaining_time_in_millis() / 1000 if context else None
    return _json(200, asistan.yanitla(no, mesaj.strip(), istek.get("baglam"), istek.get("gecmis"), kalan))


def lambda_handler(event, context):
    http = event.get("requestContext", {}).get("http", {})
    yontem = http.get("method") or event.get("httpMethod") or "POST"
    if yontem == "OPTIONS":
        return {"statusCode": 204, "headers": CORS, "body": ""}
    if yontem == "GET":
        return _sayfa() if http.get("path", "/") == "/" else _json(404, {"hata": "Sayfa bulunamadı."})
    try:
        istek = _istek_coz(event)
    except ValueError:  # JSON ve UTF-8 hataları da ValueError'dır
        return _json(400, {"hata": "İstek okunamadı."})

    islem = istek.get("islem", "sohbet")
    try:
        if islem == "giris":
            no, sifre = istek.get("no"), istek.get("sifre")
            if not isinstance(no, str) or not isinstance(sifre, str) or len(no) > 20 or len(sifre) > 128:
                return _json(400, {"hata": "Öğrenci numarası ve şifre gerekli."})
            anahtar, hata = kimlik.giris(no.strip(), sifre)
            return _json(401, {"hata": hata}) if hata else _json(200, {"anahtar": anahtar, "veri": obs.panel(no.strip())})

        no = kimlik.anahtar_coz(istek.get("anahtar"))
        # Girişsiz sohbet serbesttir; süresi dolmuş anahtar ise sessizce misafire çevrilmez.
        if no is None and (islem != "sohbet" or istek.get("anahtar")):
            return _json(401, {"hata": "Oturumunuz sona erdi. Lütfen tekrar giriş yapın.", "oturum": False})
        if islem == "sohbet":
            return _sohbet(no, istek, context)
        if islem == "veri":
            return _json(200, {"veri": obs.panel(no)})
        if islem in obs.ISLEMLER:
            mesaj = obs.ISLEMLER[islem](no, istek)
            return _json(200, {"mesaj": mesaj, "veri": obs.panel(no)})
        return _json(400, {"hata": "Bilinmeyen işlem."})
    except obs.IslemHatasi as h:
        return _json(409, {"hata": str(h)})
    except Exception:
        logging.exception("İşlem başarısız: %s", str(islem)[:40])
        return _json(500, {"hata": "Beklenmeyen bir sorun oluştu. Lütfen tekrar deneyin."})
