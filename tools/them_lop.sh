#!/bin/sh
# Thêm (hoặc thay) một lớp quy hoạch cắt ô từ file KMZ/KML vào trang.
#   sh tools/them_lop.sh duong/dan/file.kmz ma_lop "Tên lớp hiển thị"            (lớp mở)
#   QH_PW='mật khẩu' sh tools/them_lop.sh file.kmz ma_lop "Tên lớp" khoa          (lớp khóa bằng mật khẩu chung)
# Cần: Python 3 (pip install numpy lxml), Node.js 18+, unzip. ma_lop: chữ thường, số, gạch dưới (vd: qhpk_c1).
set -e
[ $# -ge 3 ] || { echo "Cách dùng: sh tools/them_lop.sh file.kmz ma_lop \"Tên lớp\" [khoa]"; exit 1; }
SRC="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; ID="$2"; NAME="$3"; LOCK=0; [ "$4" = "khoa" ] && LOCK=1
cd "$(dirname "$0")"
[ -d node_modules/geojson-vt ] || npm install --no-save --silent geojson-vt@3.2.1 vt-pbf@3.1.3
rm -rf work && mkdir -p work/kmz work/out
case "$SRC" in *.kml|*.KML) cp "$SRC" work/kmz/doc.kml ;; *) unzip -o -q "$SRC" -d work/kmz ;; esac
KML="$(ls work/kmz/*.kml | head -1)"
python3 convert.py "$KML" work/out
MAXZ=15 node --max-old-space-size=6000 tile.js work/out work/tiles.bin
if [ "$LOCK" = 1 ]; then node derivekey.mjs ../data/layers.json work/key; export QH_KEYFILE="$(pwd)/work/key"; else unset QH_KEYFILE; fi
node pack.mjs work/tiles.bin "../data/$ID/t" 1.5
python3 -c "import json;m=json.load(open('work/out/qhtt_t4.json',encoding='utf-8'));json.dump({k:m[k] for k in ('layers','labels','labelLayers','bbox')},open('work/meta.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))"
node wrap.mjs work/meta.json "../data/$ID/meta.txt" gz
python3 catalog.py ../data/layers.json "$ID" "$NAME" "../data/$ID/t.index.json" work/out/qhtt_t4.json "$LOCK"
rm -rf work
echo "Xong. Tải lại trang để thấy lớp mới trong nhóm “Lớp thêm”."
