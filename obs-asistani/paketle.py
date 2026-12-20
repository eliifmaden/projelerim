"""AWS Lambda'ya yüklenecek zip dosyasını hazırlar.

  python paketle.py                                     temel sürüm (ek kitaplık gerekmez)
  python paketle.py --yapay-zeka --python 3.12 --mimari x86_64    Claude destekli sürüm

--python ve --mimari, Lambda işlevinizin "Runtime settings" bölümündeki değerlerle aynı olmalıdır.
"""
import argparse
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import zipfile

KOK = os.path.dirname(os.path.abspath(__file__))
CIKTI = os.path.join(KOK, "cikti", "obs-lambda.zip")


def main():
    a = argparse.ArgumentParser(description="Lambda paketi hazırlar.")
    a.add_argument("--yapay-zeka", action="store_true")
    a.add_argument("--python", default="3.12")
    a.add_argument("--mimari", choices=["x86_64", "arm64"], default="x86_64")
    s = a.parse_args()

    anahtar = os.path.join(KOK, "lambda", "gizli_anahtar.txt")
    if not os.path.exists(anahtar):  # oturum imza anahtarı; aynı kaldıkça oturumlar geçerli kalır
        with open(anahtar, "w", encoding="ascii") as f:
            f.write(secrets.token_hex(32))

    with tempfile.TemporaryDirectory() as gecici:
        for ad in os.listdir(os.path.join(KOK, "lambda")):
            yol = os.path.join(KOK, "lambda", ad)
            if os.path.isfile(yol):
                shutil.copy(yol, gecici)
        shutil.copy(os.path.join(KOK, "arayuz.html"), gecici)
        if s.yapay_zeka:
            mimari = "x86_64" if s.mimari == "x86_64" else "aarch64"
            subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--target", gecici,
                            "--platform", f"manylinux2014_{mimari}", "--platform", f"manylinux_2_28_{mimari}",
                            "--implementation", "cp", "--python-version", s.python,
                            "--only-binary=:all:", "anthropic[bedrock]>=2,<3"], check=True)
        os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
        with zipfile.ZipFile(CIKTI, "w", zipfile.ZIP_DEFLATED) as z:
            for klasor, altlar, dosyalar in os.walk(gecici):
                altlar[:] = [k for k in altlar if k not in ("__pycache__", "bin")]
                for d in dosyalar:
                    yol = os.path.join(klasor, d)
                    bilgi = zipfile.ZipInfo.from_file(yol, os.path.relpath(yol, gecici))
                    bilgi.compress_type = zipfile.ZIP_DEFLATED
                    bilgi.external_attr = 0o644 << 16  # Windows'ta üretilen zip Lambda'da okunabilsin
                    with open(yol, "rb") as f:
                        z.writestr(bilgi, f.read())
    print(f"Hazır: {CIKTI} ({os.path.getsize(CIKTI) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
