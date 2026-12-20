"""Giriş ve oturum: PBKDF2 şifre özeti + HMAC imzalı, süreli oturum anahtarı."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

import veri

KLASOR = os.path.dirname(os.path.abspath(__file__))
OTURUM_SURESI = 8 * 3600
EN_FAZLA_HATA = 5
KILIT_SURESI = 300
TUR = 60_000

_hatalar = {}  # öğrenci no -> [hata sayısı, son hata zamanı]; kapsayıcı başına tutulur


def _anahtar_yukle():
    if os.environ.get("OBS_SECRET"):
        return os.environ["OBS_SECRET"].encode()
    yol = os.path.join(KLASOR, "gizli_anahtar.txt")
    if os.path.exists(yol):
        with open(yol, encoding="ascii") as f:
            return f.read().strip().encode()
    # Anahtar yoksa güvenli tarafta kal: oturumlar yalnızca bu kapsayıcıda geçerli olur.
    return secrets.token_bytes(32)


_ANAHTAR = _anahtar_yukle()


def _hesaplari_yukle():
    with open(os.path.join(KLASOR, "hesaplar.json"), encoding="utf-8") as f:
        return json.load(f)


_HESAPLAR = _hesaplari_yukle()


def ozet_uret(sifre, tuz=None, tur=TUR):
    tuz = tuz or secrets.token_hex(16)
    ozet = hashlib.pbkdf2_hmac("sha256", sifre.encode(), bytes.fromhex(tuz), tur).hex()
    return f"{tur}${tuz}${ozet}"


def _sifre_dogru(sifre, kayit):
    tur, tuz, _ = kayit.split("$")
    return hmac.compare_digest(ozet_uret(sifre, tuz, int(tur)), kayit)


_BOS_KAYIT = ozet_uret(secrets.token_hex(8))


def giris(no, sifre):
    """Başarılıysa (anahtar, None), değilse (None, hata mesajı) döner."""
    if veri.SERBEST_GIRIS:
        if no and sifre:
            return anahtar_uret(no), None
        return None, "Öğrenci numarası ve şifre gerekli."
    an = time.time()
    sayi, son = _hatalar.get(no, (0, 0))
    if sayi >= EN_FAZLA_HATA and an - son < KILIT_SURESI:
        return None, "Çok fazla hatalı deneme yapıldı. 5 dakika sonra tekrar deneyin."
    # Numara kayıtlı olmasa da aynı hesap yapılır; yanıt süresi numarayı ele vermez.
    kayit = _HESAPLAR.get(no)
    if _sifre_dogru(sifre, kayit or _BOS_KAYIT) and kayit:
        _hatalar.pop(no, None)
        return anahtar_uret(no), None
    if an - son >= KILIT_SURESI:
        sayi = 0
    if len(_hatalar) > 5000:
        _hatalar.clear()
    _hatalar[no] = (sayi + 1, an)
    return None, "Öğrenci numarası veya şifre hatalı."


def _b64(veri):
    return base64.urlsafe_b64encode(veri).rstrip(b"=").decode()


def _imza(govde):
    return _b64(hmac.new(_ANAHTAR, govde.encode(), hashlib.sha256).digest())


def anahtar_uret(no, sure=OTURUM_SURESI):
    govde = _b64(json.dumps({"no": no, "son": int(time.time()) + sure}).encode())
    return f"{govde}.{_imza(govde)}"


def anahtar_coz(anahtar):
    """Geçerli oturumun öğrenci numarasını, değilse None döner."""
    try:
        govde, imza = anahtar.split(".")
        if not hmac.compare_digest(imza.encode(), _imza(govde).encode()):
            return None
        oturum = json.loads(base64.urlsafe_b64decode(govde + "=" * (-len(govde) % 4)))
        return oturum["no"] if oturum["son"] > time.time() else None
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


if __name__ == "__main__":
    # Yeni şifre özeti üretmek için: python kimlik.py
    import getpass
    print(ozet_uret(getpass.getpass("Yeni şifre: ")))
