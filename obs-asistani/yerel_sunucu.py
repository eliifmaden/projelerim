"""Lambda kodunu AWS'ye yüklemeden bilgisayarda çalıştırır: python yerel_sunucu.py -> http://localhost:8000"""
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(KOK, "lambda"))
import lambda_function  # noqa: E402

lambda_function._sayfa.__globals__["KLASOR"] = KOK  # arayüzü kopyalamadan kök klasörden oku


class Sunucu(BaseHTTPRequestHandler):
    def _calistir(self):
        boy = int(self.headers.get("Content-Length") or 0)
        yanit = lambda_function.lambda_handler({
            "requestContext": {"http": {"method": self.command, "path": self.path.split("?")[0]}},
            "body": self.rfile.read(boy).decode("utf-8") if boy else None}, None)
        govde = yanit["body"].encode("utf-8")
        self.send_response(yanit["statusCode"])
        for ad, deger in yanit["headers"].items():
            self.send_header(ad, deger)
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    do_GET = do_POST = do_OPTIONS = _calistir


if __name__ == "__main__":
    kapi = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"OBS çalışıyor: http://localhost:{kapi}  (durdurmak için Ctrl+C)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", kapi), Sunucu).serve_forever()
