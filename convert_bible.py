#!/usr/bin/env python3
"""Ubah teks Alkitab (CSV / TXT / JSON) menjadi file .json untuk Impor di aplikasi Alkitab Multibahasa.

Contoh:
  python convert_bible.py tb.csv --lang id --code TB --name "Terjemahan Baru" -o TB.json
  python convert_bible.py kjv.txt --lang en --code KJV2 --name "KJV (salinan saya)"

Format input yang dikenali (otomatis menurut ekstensi):
  .csv / .tsv : kolom  kitab, pasal, ayat, teks   (kitab boleh nomor 1-66, nama Indonesia, atau nama Inggris)
                baris pertama boleh berupa header
  .txt        : satu ayat per baris, contoh:  Yohanes 3:16 Karena begitu besar kasih Allah...
                atau:                          John 3:16<TAB>For God so loved...
  .json       : [{"book":"John","chapter":3,"verse":16,"text":"..."}, ...]
                atau {"John":{"3":{"16":"..."}}}  atau {"verses":[...]}

Hasil: {"lang","code","name","verses":{"Yohanes 3:16":"teks", ...}} dengan nama kitab Indonesia
(sama dengan yang dipakai aplikasi), terurut menurut urutan Alkitab.
Pastikan Anda berhak memakai teks tersebut (versi modern biasanya berhak cipta).
"""
import argparse, csv, json, re, sys

ID = ("Kejadian,Keluaran,Imamat,Bilangan,Ulangan,Yosua,Hakim-hakim,Rut,1 Samuel,2 Samuel,1 Raja-raja,2 Raja-raja,"
      "1 Tawarikh,2 Tawarikh,Ezra,Nehemia,Ester,Ayub,Mazmur,Amsal,Pengkhotbah,Kidung Agung,Yesaya,Yeremia,Ratapan,"
      "Yehezkiel,Daniel,Hosea,Yoel,Amos,Obaja,Yunus,Mikha,Nahum,Habakuk,Zefanya,Hagai,Zakharia,Maleakhi,Matius,Markus,"
      "Lukas,Yohanes,Kisah Para Rasul,Roma,1 Korintus,2 Korintus,Galatia,Efesus,Filipi,Kolose,1 Tesalonika,"
      "2 Tesalonika,1 Timotius,2 Timotius,Titus,Filemon,Ibrani,Yakobus,1 Petrus,2 Petrus,1 Yohanes,2 Yohanes,"
      "3 Yohanes,Yudas,Wahyu").split(",")
EN = ("Genesis,Exodus,Leviticus,Numbers,Deuteronomy,Joshua,Judges,Ruth,1 Samuel,2 Samuel,1 Kings,2 Kings,"
      "1 Chronicles,2 Chronicles,Ezra,Nehemiah,Esther,Job,Psalms,Proverbs,Ecclesiastes,Song of Solomon,Isaiah,"
      "Jeremiah,Lamentations,Ezekiel,Daniel,Hosea,Joel,Amos,Obadiah,Jonah,Micah,Nahum,Habakkuk,Zephaniah,Haggai,"
      "Zechariah,Malachi,Matthew,Mark,Luke,John,Acts,Romans,1 Corinthians,2 Corinthians,Galatians,Ephesians,"
      "Philippians,Colossians,1 Thessalonians,2 Thessalonians,1 Timothy,2 Timothy,Titus,Philemon,Hebrews,James,"
      "1 Peter,2 Peter,1 John,2 John,3 John,Jude,Revelation").split(",")

def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

ALIAS = {}
for i, (a, b) in enumerate(zip(ID, EN)):
    ALIAS[norm(a)] = i
    ALIAS[norm(b)] = i
for k, v in {"psalm": 18, "psalms": 18, "songofsongs": 21, "canticles": 21, "revelations": 65,
             "kisahrasul": 43, "kisahpararasul": 43, "mazmurdaud": 18, "hakim": 6, "rajaraja1": 10}.items():
    ALIAS[k] = v

def book_index(b):
    b = str(b).strip()
    if b.isdigit() and 1 <= int(b) <= 66:
        return int(b) - 1
    i = ALIAS.get(norm(b))
    if i is None:
        raise ValueError("Nama kitab tidak dikenal: %r" % b)
    return i

def rows_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        head = f.read(4096); f.seek(0)
        dialect = csv.excel_tab if head.count("\t") > head.count(",") else csv.excel
        for r in csv.reader(f, dialect):
            if len(r) < 4 or not r[1].strip().isdigit():
                continue  # lewati header / baris rusak
            yield r[0], int(r[1]), int(r[2]), ",".join(r[3:]) if dialect is csv.excel else "\t".join(r[3:])

LINE = re.compile(r"^\s*((?:[123]\s*)?[A-Za-z][A-Za-z .\-]*?)\s+(\d+)\s*[:.]\s*(\d+)\s*[\t ]\s*(.+?)\s*$")

def rows_txt(path):
    with open(path, encoding="utf-8-sig") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            m = LINE.match(line)
            if not m:
                print("Baris %d dilewati: %s" % (n, line[:60].strip()), file=sys.stderr)
                continue
            yield m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)

def rows_json(path):
    with open(path, encoding="utf-8-sig") as f:
        d = json.load(f)
    if isinstance(d, dict) and isinstance(d.get("verses"), list):
        d = d["verses"]
    if isinstance(d, list):
        for x in d:
            b = x.get("book") or x.get("book_name") or x.get("b")
            yield b, int(x.get("chapter") or x.get("c")), int(x.get("verse") or x.get("v")), x.get("text") or x.get("t")
    else:
        for b, chs in d.items():
            for c, vs in chs.items():
                for v, t in vs.items():
                    yield b, int(c), int(v), t

def main():
    ap = argparse.ArgumentParser(description="Konversi Alkitab ke format impor Alkitab Multibahasa")
    ap.add_argument("input")
    ap.add_argument("--lang", required=True, help="id, ko, en, ja, zh, es, fr, tl")
    ap.add_argument("--code", required=True, help="kode singkat, contoh TB (jangan sama dengan versi bawaan)")
    ap.add_argument("--name", required=True, help="nama versi")
    ap.add_argument("-o", "--output")
    a = ap.parse_args()
    ext = a.input.lower().rsplit(".", 1)[-1]
    rows = rows_csv(a.input) if ext in ("csv", "tsv") else rows_json(a.input) if ext == "json" else rows_txt(a.input)
    found = {}
    for b, c, v, t in rows:
        try:
            i = book_index(b)
        except ValueError as e:
            print(e, file=sys.stderr); continue
        t = re.sub(r"\s+", " ", (t or "")).strip()
        if t:
            found[(i, c, v)] = t
    if not found:
        sys.exit("Tidak ada ayat yang terbaca. Periksa format input.")
    verses = {"%s %d:%d" % (ID[i], c, v): found[(i, c, v)] for (i, c, v) in sorted(found)}
    out = a.output or "%s.json" % a.code
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"lang": a.lang, "code": a.code, "name": a.name, "verses": verses}, f, ensure_ascii=False)
    print("Selesai: %d ayat -> %s" % (len(verses), out))

if __name__ == "__main__":
    main()
