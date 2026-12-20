# ISUBÜ OBS ve Akıllı Asistan

Arayüz, OBS işlemleri ve sohbet tek bir AWS Lambda işlevinde çalışır. Function URL tarayıcıda açılınca arayüz gelir, aynı adrese yapılan POST istekleri OBS ve sohbet isteklerini yanıtlar.

## Bilgisayarda deneme

```powershell
python yerel_sunucu.py
```

http://localhost:8000 adresini açın.

## Giriş

Serbest giriş açıktır: her numara ve şifre kabul edilir. `2026000001` ve `2026000002` iki örnek öğrencinin sayfasını açar; başka numaralar "Misafir Öğrenci" adlı örnek sayfayı görür. Şifre kontrolü olmadığı için aynı numarayı yazan herkes o numarayla yapılan işlemleri görür.

Yalnızca `lambda/hesaplar.json` dosyasındaki hesapların girebilmesi için Lambda'ya `OBS_SERBEST_GIRIS` = `kapali` ortam değişkenini ekleyin ve `arayuz.html` giriş ekranındaki "örnek proje" notunu değiştirin. Gerçek öğrenci verisi bağlamadan veya ücretli yapay zekâyı açmadan önce serbest girişi mutlaka kapatın.

## AWS Lambda'ya yükleme

1. Lambda konsolunda (bölge: `eu-north-1`) mevcut işlevinizi açın. **Actions > Export function > Download deployment package** ile eski kodu yedekleyin.
2. **Code > Runtime settings** bölümünde Runtime'ın Python, Handler'ın `lambda_function.lambda_handler` olduğunu kontrol edin.
3. `python paketle.py` çalıştırın. **Code > Upload from > .zip file** ile `cikti/obs-lambda.zip` dosyasını yükleyin.
4. **Configuration > General configuration**: bellek 512 MB, zaman aşımı 30 saniye.
5. Function URL'yi tarayıcıda açıp giriş yapın.

`gizli_anahtar.txt` oturumları imzalar. Paylaşmayın; isterseniz yerine `OBS_SECRET` ortam değişkenini kullanın.

## Kayıtların kalıcı olması (DynamoDB)

Bu adım yapılmazsa belge talepleri, ders seçimi, randevu ve mesajlar bellekte tutulur ve Lambda yenilenince silinir.

1. DynamoDB'de `obs-kayit` adlı tablo oluşturun. Partition key: `no` (String). Kapasite: On-demand.
2. Lambda rolüne bu tablo için `dynamodb:GetItem` ve `dynamodb:PutItem` izni verin.
3. Lambda ortam değişkeni ekleyin: `OBS_TABLO` = `obs-kayit`.

## Yapay zekâ (isteğe bağlı, ücretli)

Kapalıyken asistan kural tabanlı çalışır. Açıkken kuralların anlayamadığı veya uzun sorular Amazon Bedrock üzerindeki Claude'a gider. Her çağrı AWS hesabınıza ücret yansıtır.

1. Bedrock konsolunda modele erişimi açın.
2. Lambda rolüne `bedrock-mantle:CreateInference` izni verin.
3. Paketi işlevinizin Python sürümü ve mimarisiyle hazırlayıp yükleyin. Paket 10 MB'tan büyük olduğu için konsol **Upload from > Amazon S3 location** isteyebilir.

```powershell
python paketle.py --yapay-zeka --python 3.12 --mimari x86_64
```

4. Ortam değişkeni ekleyin: `OBS_YAPAY_ZEKA` = `acik`.

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `OBS_MODEL` | `anthropic.claude-opus-5-5` | Bedrock model kimliği |
| `OBS_GUNLUK_SINIR` | `40` | Öğrenci başına günlük yapay zekâ sorusu (kalıcı sayım için DynamoDB gerekir) |
| `OBS_IZINLI_KAYNAK` | `*` | Arayüzü başka adreste barındırıyorsanız o adres |

## Örnek veriler

`lambda/veri.py` içinde bölüm adı ile bu dönemin ders kodları ve adları gerçektir; hocalar, saatler, derslikler, AKTS değerleri, notlar, diğer dönemlerin dersleri, menü ve ücretler uydurmadır. Not aralıkları, %40/%60 ağırlık, final alt sınırı (50), %30 devamsızlık ve AKTS sınırları da örnek değerlerdir; üniversite yönetmeliğiyle karşılaştırın. Sınav tarihleri, yemekhane ve kütüphane saatleri ile belge bilgileri önceki chatbottan alındı.

Gerçek öğrenci bilgisi girmeden önce üniversitenin kimlik doğrulama sistemine bağlanılmalıdır.

## Dosyalar

| Dosya | Görev |
|---|---|
| `arayuz.html` | Arayüz |
| `lambda/lambda_function.py` | Lambda girişi |
| `lambda/asistan.py` | Sohbet motoru |
| `lambda/yapayzeka.py` | Bedrock bağlantısı |
| `lambda/obs.py` | OBS kuralları ve işlemleri |
| `lambda/veri.py` | Örnek veriler ve ayarlar |
| `lambda/kimlik.py`, `lambda/depo.py` | Oturum ve kayıt saklama |
| `testler/` | `python -m unittest discover -s testler` |