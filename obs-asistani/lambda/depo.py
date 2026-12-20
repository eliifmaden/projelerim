"""Öğrencinin değişen kayıtları (talepler, ders seçimi, mesajlar...).

OBS_TABLO ortam değişkeni varsa DynamoDB'de (bölümleme anahtarı: "no", metin) kalıcı tutulur.
Yoksa bellekte tutulur: deneme için yeterlidir ama Lambda kapsayıcısı yenilenince sıfırlanır.
"""
import copy
import json
import os

TABLO = os.environ.get("OBS_TABLO")

BOS = {"belgeler": [], "secim": {"dersler": [], "durum": "taslak"}, "mesajlar": [],
       "randevular": [], "rezervasyonlar": [], "iletisim": {}, "okunan": [], "ai": {}}

_bellek = {}
_tablo = None


def kalici():
    return bool(TABLO)


def _dynamo():
    global _tablo
    if _tablo is None:
        import boto3
        _tablo = boto3.resource("dynamodb").Table(TABLO)
    return _tablo


def _yukle(no):
    if not TABLO:
        return copy.deepcopy(_bellek.get(no, {})), 0
    oge = _dynamo().get_item(Key={"no": no}, ConsistentRead=True).get("Item")
    return (json.loads(oge["veri"]), int(oge["surum"])) if oge else ({}, 0)


def oku(no):
    veri, _ = _yukle(no)
    return {**copy.deepcopy(BOS), **veri}


def guncelle(no, islem):
    """Kaydı okur, islem(kayit) ile değiştirir ve yazar; islem'in sonucunu döndürür.

    Aynı anda iki istek gelirse sürüm denetimi sayesinde hiçbir değişiklik kaybolmaz.
    """
    for _ in range(5):
        veri, surum = _yukle(no)
        kayit = {**copy.deepcopy(BOS), **veri}
        sonuc = islem(kayit)
        if not TABLO:
            _bellek[no] = kayit
            return sonuc
        tablo = _dynamo()
        try:
            tablo.put_item(
                Item={"no": no, "veri": json.dumps(kayit, ensure_ascii=False), "surum": surum + 1},
                ConditionExpression="attribute_not_exists(#n) OR surum = :s",
                ExpressionAttributeNames={"#n": "no"},
                ExpressionAttributeValues={":s": surum})
            return sonuc
        except tablo.meta.client.exceptions.ConditionalCheckFailedException:
            continue
    raise RuntimeError("Kayıt güncellenemedi, lütfen tekrar deneyin.")
