"""meta-feed.csv'deki stok ve fiyatı Ticimax XML'inden günceller.
Görsel, başlık, açıklama ve link olduğu gibi kalır; yalnız availability, price, sale_price değişir."""
import csv, os, sys, urllib.request, xml.etree.ElementTree as ET

FEED = os.path.join(os.path.dirname(__file__), '..', 'meta-feed.csv')
XML_URL = os.environ['TICIMAX_FEED_URL']
MIN_STOK = int(os.environ.get('MIN_STOK') or 1)  # bu adedin altı "tükendi" sayılır

req = urllib.request.Request(XML_URL, headers={'User-Agent': 'katalog-stok/1.0'})
with urllib.request.urlopen(req, timeout=120) as r:
    root = ET.fromstring(r.read())

var = {}
for urun in root.iter('Urun'):
    for s in urun.iter('Secenek'):
        vid = (s.findtext('VaryasyonID') or '').strip()
        if not vid:
            continue
        satis = float(s.findtext('SatisFiyati') or 0)
        ind = float(s.findtext('IndirimliFiyat') or 0)
        var[vid] = (int(float(s.findtext('StokAdedi') or 0)), satis, ind)
if len(var) < 500:
    sys.exit(f'Ticimax XML eksik görünüyor ({len(var)} varyasyon); güncelleme yapılmadı.')

with open(FEED, newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    cols = reader.fieldnames
    rows = list(reader)

degisen = 0
for row in rows:
    v = var.get(row['id'])
    if v is None:
        yeni = {'availability': 'out of stock'}  # Ticimax'ten kalkmış
    else:
        stok, satis, ind = v
        yeni = {
            'availability': 'in stock' if stok >= MIN_STOK else 'out of stock',
            'price': f'{satis:.2f} TRY',
            'sale_price': f'{ind:.2f} TRY' if 0 < ind < satis else '',
        }
    if any(row.get(k, '') != val for k, val in yeni.items()):
        degisen += 1
        row.update(yeni)

with open(FEED, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=cols, lineterminator='\r\n')
    w.writeheader()
    w.writerows(rows)

stokta = sum(r['availability'] == 'in stock' for r in rows)
print(f'{len(rows)} ürün, {degisen} değişti, {stokta} stokta')
