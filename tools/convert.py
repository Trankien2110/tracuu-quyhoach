"""Chuyển doc.kml (QHTT phê duyệt T4) thành dữ liệu lớp: ô đất, nét, chữ, thông tin lớp CAD.
Chạy: python3 -I convert.py doc.kml outdir"""
import sys, json, re, math
import numpy as np
from lxml import etree

NS = '{http://www.opengis.net/kml/2.2}'
src, out = sys.argv[1], sys.argv[2]

# ---------- WGS84 -> VN-2000 (TM, KTT 105°, k0=0.9999), QĐ 05/2007/QĐ-BTNMT ----------
a = 6378137.0; f = 1 / 298.257223563; e2 = f * (2 - f); b = a * (1 - f); ep2 = e2 / (1 - e2)
n = f / (2 - f); n2, n3, n4 = n * n, n ** 3, n ** 4
A = a / (1 + n) * (1 + n2 / 4 + n4 / 64)
al = [0, n / 2 - 2 * n2 / 3 + 5 * n3 / 16 + 41 * n4 / 180, 13 * n2 / 48 - 3 * n3 / 5 + 557 * n4 / 1440,
      61 * n3 / 240 - 103 * n4 / 140, 49561 * n4 / 161280]
ee = math.sqrt(e2); D2R = math.pi / 180; S2R = math.pi / (180 * 3600)
DX, DY, DZ = -191.90441429, -39.30318279, -111.45032835
# Dấu góc xoay chọn theo cách KMZ được tạo (khớp điểm kiểm tra X(N)=2.313.834,665; Y(E)=580.135,740 tới 1 mm)
RX, RY, RZ = 0.00928836 * S2R, -0.01975479 * S2R, 0.00427372 * S2R
M = 1 + 0.252906278e-6


def wgs_to_vn(lon, lat, lon0=105.0, k0=0.9999):
    p = lat * D2R; l = lon * D2R; sp = np.sin(p); N = a / np.sqrt(1 - e2 * sp * sp)
    x = N * np.cos(p) * np.cos(l); y = N * np.cos(p) * np.sin(l); z = N * (1 - e2) * sp
    xt, yt, zt = (x - DX) / M, (y - DY) / M, (z - DZ) / M
    X = xt + RZ * yt - RY * zt; Y = -RZ * xt + yt + RX * zt; Z = RY * xt - RX * yt + zt
    pp = np.hypot(X, Y); th = np.arctan2(Z * a, pp * b)
    phi = np.arctan2(Z + ep2 * b * np.sin(th) ** 3, pp - e2 * a * np.cos(th) ** 3)
    lam = np.arctan2(Y, X) - lon0 * D2R
    s = np.sin(phi); t = np.sinh(np.arctanh(s) - ee * np.arctanh(ee * s))
    xi1 = np.arctan2(t, np.cos(lam)); eta1 = np.arctanh(np.sin(lam) / np.sqrt(1 + t * t))
    xi, eta = xi1.copy(), eta1.copy()
    for j in range(1, 5):
        xi += al[j] * np.sin(2 * j * xi1) * np.cosh(2 * j * eta1)
        eta += al[j] * np.cos(2 * j * xi1) * np.sinh(2 * j * eta1)
    return 500000 + k0 * A * eta, k0 * A * xi   # (E = Y, N = X)


def ring_area(ring):
    E, N = wgs_to_vn(ring[:, 0], ring[:, 1])
    return 0.5 * (np.dot(E, np.roll(N, -1)) - np.dot(N, np.roll(E, -1)))


# ---------- Tên loại đất theo tên lớp CAD ----------
LAND = [
    (r'donvio_?noido', 'Đất đơn vị ở (khu vực nội đô)'), (r'pho\s*co\b', 'Đất khu phố cổ'), (r'pho\s*cu\b', 'Đất khu phố cũ'),
    (r'donvio', 'Đất đơn vị ở'), (r'dancunt', 'Đất dân cư nông thôn'), (r'langxom', 'Đất làng xóm'),
    (r'honhop', 'Đất hỗn hợp'), (r'dvcc', 'Đất dịch vụ - công cộng đô thị'), (r'dichvu', 'Đất dịch vụ đô thị'),
    (r'coquandothi', 'Đất cơ quan, trụ sở cấp đô thị'), (r'coquan', 'Đất cơ quan, trụ sở (ngoài đô thị)'),
    (r'cayxanhcc', 'Đất cây xanh sử dụng công cộng'), (r'cayxanh\s*sinhthai', 'Đất cây xanh sinh thái'),
    (r'cayxanhcd|cayxanhchuyendung', 'Đất cây xanh chuyên dụng'), (r'cayxanhsdhc', 'Đất cây xanh sử dụng hạn chế'),
    (r'htkt\s*\+\s*tod', 'Đất hạ tầng kỹ thuật đầu mối kết hợp phát triển đô thị (TOD)'),
    (r'tt\s*cum\s*xa|tt\s*cumxa', 'Đất trung tâm cụm xã'), (r'thpt', 'Đất trường THPT'), (r'truongmn', 'Đất trường mầm non'),
    (r'dexuat\s*ptdt', 'Khu vực đề xuất phát triển đô thị'), (r'phattriendothi', 'Đất phát triển đô thị'),
    (r'duan\s*cnc|_cnc$', 'Đất khu công nghệ cao'),
    (r'htkhacdothi', 'Đất hạ tầng kỹ thuật khác cấp đô thị'), (r'htkhacdoingoai', 'Đất hạ tầng kỹ thuật khác ngoài đô thị'),
    (r'xulychatthairan', 'Đất khu xử lý chất thải rắn'), (r'baidoxe', 'Đất bãi đỗ xe'), (r'hatang', 'Đất hạ tầng kỹ thuật khác'),
    (r'khu\s*congnghiep', 'Đất khu công nghiệp'), (r'c[uụ]m\s*congnghiep', 'Đất cụm công nghiệp'),
    (r'logistics|kho\s*tang', 'Đất logistics, kho tàng'),
    (r'tohop', 'Đất tổ hợp đào tạo, y tế, văn hóa, thể dục thể thao'), (r'daotao', 'Đất cơ sở đào tạo, nghiên cứu'),
    (r'dulich', 'Đất du lịch'), (r'yte', 'Đất y tế'), (r'vanhoathethao|theducthethao', 'Đất văn hóa, thể dục thể thao'),
    (r'ditich|tongiao', 'Đất di tích, tôn giáo, tín ngưỡng'), (r'anninh', 'Đất an ninh'), (r'quocphong', 'Đất quốc phòng'),
    (r'nghia\s*trang', 'Đất nghĩa trang'), (r'nongnghiep', 'Đất nông nghiệp'), (r'trongtrot', 'Đất trồng trọt khác'),
    (r'rungdacdung', 'Đất rừng đặc dụng'), (r'rungphongho', 'Đất rừng phòng hộ'), (r'rungsanxuat', 'Đất rừng sản xuất'),
    (r'thuysan', 'Đất nuôi trồng thủy sản'), (r'honuoc', 'Mặt nước hồ, ao, đầm'), (r'songsuoi', 'Mặt nước sông, suối, kênh rạch'),
    (r'dutru', 'Đất dự trữ phát triển'),
]
LAND = [(re.compile(p, re.I), v) for p, v in LAND]


def land_name(nm):
    low = nm.lower()
    if 'mat nuoc' in low or 'nenmatnuoc' in low:
        return 'Mặt nước quy hoạch' if 'quy hoach' in low else 'Mặt nước hiện có' if 'hien co' in low else 'Mặt nước'
    if 'dat' not in low:
        return ''
    tail = re.sub(r'^.*?DAT_?', '', nm, flags=re.I)
    for r, v in LAND:
        if r.search(tail):
            return v
    for r, v in LAND:
        if r.search(nm):
            return v
    return ''


def group_of(nm):
    m = re.match(r'^(?:X_.*\$0\$)?(\d)?_?(HT|QHDD|QHDH)_', nm)
    if m:
        return {'HT': 'ht', 'QHDD': 'dd', 'QHDH': 'dh'}[m.group(2)]
    if re.match(r'^(HT|QHDD|QHDH)_', nm):
        return {'HT': 'ht', 'QHDD': 'dd', 'QHDH': 'dh'}[nm.split('_')[0]]
    return ''


SKIP = re.compile(r'^(Defpoints|X_viewport.*|KÍCH THƯỚC.*|Check Boundary Hatch|!check)$', re.I)
SYMBOL = re.compile(r'(^\d_KH |KY HIEU|KIHIEU|a ky hieu|^B_Tram bom|Tram_Bom)', re.I)

# ---------- TCVN3 -> Unicode cho chữ ghi chú cũ ----------
TCVN3 = dict(zip(
    'µ¶·¸¹¨»¼½¾Æ©ÇÈÉÊË®ÌÎÏÐÑªÒÓÔÕÖ×ØÜÝÞßáâãä«åæçèé¬êëìíîïñòóô\xadõö÷øùúûüýþ¡¢§£¤¥¦',
    'àảãáạăằẳẵắặâầẩẫấậđèẻẽéẹêềểễếệìỉĩíịòỏõóọôồổỗốộơờởỡớợùủũúụưừửữứựỳỷỹýỵĂÂĐÊÔƠƯ'))
VN_LATIN1 = set('ÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝàáâãèéêìíòóôõùúý')
TCVN3_ONLY = set(TCVN3) - VN_LATIN1


def clean_text(s):
    s = s or ''
    s = re.sub(r'\\?[pP]?i-?[\d.]+(,[^;]*)?;', ' ', s)    # mã định dạng MTEXT còn sót
    s = re.sub(r'\\[PpLlOoKk]', ' ', s)
    if any(c in TCVN3_ONLY for c in s):
        s = ''.join(TCVN3.get(c, c) for c in s).upper()
    return re.sub(r'\s+', ' ', s).strip()


def kcolor(k):
    k = (k or 'ffffffff').strip().lower()
    return '#' + k[6:8] + k[4:6] + k[2:4]


def coords(el):
    pts = []
    for tok in el.text.split():
        p = tok.split(',')
        pts.append((round(float(p[0]), 7), round(float(p[1]), 7)))
    return pts


styles = {}
layers = {}      # name -> info
fills, lines, labels = [], [], []
path = []
doc = {'name': 'Lớp quy hoạch', 'desc': ''}

for ev, el in etree.iterparse(src, events=('start', 'end'), huge_tree=True):
    tag = el.tag[len(NS):] if el.tag.startswith(NS) else el.tag
    if ev == 'start':
        if tag == 'Folder':
            path.append(None)
        continue
    if tag == 'name' and el.getparent().tag == NS + 'Folder':
        path[-1] = el.text
    elif tag in ('name', 'description') and el.getparent().tag == NS + 'Document':
        doc['name' if tag == 'name' else 'desc'] = (el.text or '').strip()
    elif tag == 'Style':
        s = {}
        ls = el.find(NS + 'LineStyle'); ps = el.find(NS + 'PolyStyle'); lb = el.find(NS + 'LabelStyle')
        if ls is not None:
            s['lc'] = kcolor(ls.findtext(NS + 'color')); s['lw'] = float(ls.findtext(NS + 'width') or 1)
        if ps is not None:
            s['pc'] = kcolor(ps.findtext(NS + 'color')); s['fill'] = (ps.findtext(NS + 'fill') or '1') == '1'
        if lb is not None:
            s['tc'] = kcolor(lb.findtext(NS + 'color'))
        styles[el.get('id')] = s
    elif tag == 'Folder':
        path.pop(); el.clear()
    elif tag == 'Placemark':
        named = [p for p in path if p]
        st = styles.get((el.findtext(NS + 'styleUrl') or '#').lstrip('#'), {})
        pts = el.findall('.//' + NS + 'Point')
        if pts and named and named[0] == 'CHỮ - GHI CHÚ':
            lname = named[-1]
            txt = clean_text(el.findtext(NS + 'name'))
            if txt:
                c = coords(pts[0].find(NS + 'coordinates'))[0]
                labels.append([c[0], c[1], txt, lname, st.get('tc', '#ffffff')])
            el.clear(); continue
        if pts and not el.findall('.//' + NS + 'LineString') and not el.findall('.//' + NS + 'Polygon'):
            el.clear(); continue   # điểm đánh dấu lẻ
        lname = named[-1] if named else '0'
        if SKIP.match(lname):
            el.clear(); continue
        L = layers.setdefault(lname, {'n': lname, 'polys': 0, 'lines': 0, 'colors': {}})
        for pg in el.iter(NS + 'Polygon'):
            outer = pg.find(NS + 'outerBoundaryIs/' + NS + 'LinearRing/' + NS + 'coordinates')
            if outer is None:
                continue
            rings = [coords(outer)] + [coords(c) for c in pg.findall(NS + 'innerBoundaryIs/' + NS + 'LinearRing/' + NS + 'coordinates')]
            rings = [r for r in rings if len(r) >= 4]
            if not rings:
                continue
            # vòng lồng nhau: độ sâu chẵn là vùng tô, lẻ là lỗ (như hatch CAD, tô chẵn lẻ)
            ar = [ring_area(np.array(r)) for r in rings]
            order = sorted(range(len(rings)), key=lambda k: -abs(ar[k]))
            def pip(x, y, r):
                ins = False; j = len(r) - 1
                for i in range(len(r)):
                    xi, yi = r[i]; xj, yj = r[j]
                    if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: ins = not ins
                    j = i
                return ins
            dep = {}
            for a_ in range(len(order)):
                k = order[a_]; x0, y0 = rings[k][0]
                dep[k] = sum(1 for b_ in range(a_) if abs(ar[order[b_]]) > abs(ar[k]) and pip(x0, y0, rings[order[b_]]))
            polys = []
            for k in order:
                if dep[k] % 2 == 0: polys.append([k])
                else:
                    best = None
                    for P in polys:
                        if abs(ar[P[0]]) > abs(ar[k]) and pip(rings[k][0][0], rings[k][0][1], rings[P[0]]) and (best is None or abs(ar[P[0]]) < abs(ar[best[0]])): best = P
                    if best: best.append(k)
            area = sum(abs(ar[k]) * (1 if dep[k] % 2 == 0 else -1) for k in range(len(rings)))
            out_rings = []
            for P in polys:
                rr = []
                for n_, k in enumerate(P):
                    r = list(rings[k])
                    if (ar[k] > 0) != (n_ == 0): r.reverse()   # ngoài ngược chiều kim đồng hồ, lỗ cùng chiều
                    rr.append(r)
                out_rings.append(rr)
            rings = out_rings[0] if len(out_rings) == 1 else out_rings
            multi = len(out_rings) > 1
            col = st.get('pc', '#888888')
            fills.append({'l': lname, 'c': col, 'a': round(area, 1), 'r': rings, 'm': multi})
            L['polys'] += 1; L['colors'][col] = L['colors'].get(col, 0) + 1
        for ln in el.iter(NS + 'LineString'):
            c = coords(ln.find(NS + 'coordinates'))
            if len(c) >= 2:
                lines.append({'l': lname, 'c': st.get('lc', '#ffffff'), 'w': st.get('lw', 1), 'p': c})
                L['lines'] += 1
        el.clear()

# ---------- Bảng lớp ----------
names = sorted(layers)
for nm in names:
    L = layers[nm]
    L['lu'] = land_name(nm)
    L['g'] = group_of(nm)
    L['k'] = 'kh' if SYMBOL.search(nm) else ('dat' if L['lu'] else ('fill' if L['polys'] else 'line'))
    L['c'] = max(L['colors'], key=L['colors'].get) if L['colors'] else None
    del L['colors']
    L['area'] = round(sum(f['a'] for f in fills if f['l'] == nm), 1)
idx = {nm: i for i, nm in enumerate(names)}

# Thứ tự vẽ: ô đất lớn trước, ô nhỏ đè lên; ký hiệu vẽ sau cùng
fills.sort(key=lambda f: (layers[f['l']]['k'] == 'kh', -f['a']))


def feat(geom_type, coords_, props):
    return {'type': 'Feature', 'geometry': {'type': geom_type, 'coordinates': coords_}, 'properties': props}


with open(out + '/fills.geojson', 'w') as fo:
    fo.write('{"type":"FeatureCollection","features":[\n')
    for i, f in enumerate(fills):
        fo.write((',\n' if i else '') + json.dumps(feat('MultiPolygon' if f['m'] else 'Polygon', f['r'], {'i': i + 1, 'l': idx[f['l']], 'c': f['c'], 'a': f['a']}), separators=(',', ':')))
    fo.write('\n]}')
with open(out + '/lines.geojson', 'w') as fo:
    fo.write('{"type":"FeatureCollection","features":[\n')
    for i, f in enumerate(lines):
        fo.write((',\n' if i else '') + json.dumps(feat('LineString', f['p'], {'l': idx[f['l']], 'c': f['c'], 'w': f['w']}), separators=(',', ':')))
    fo.write('\n]}')

lab_layers = sorted({x[3] for x in labels})
for x in labels:
    x[3] = lab_layers.index(x[3])
allx = [p[0] for f in fills for p in (f['r'][0][0] if f['m'] else f['r'][0])] + [p[0] for f in lines for p in f['p']]
ally = [p[1] for f in fills for p in (f['r'][0][0] if f['m'] else f['r'][0])] + [p[1] for f in lines for p in f['p']]
meta = {
    'name': doc['name'],
    'src': (re.search(r'Chuyển từ (.+?) bằng', doc['desc']) or [None, ''])[1],
    'bbox': [min(allx), min(ally), max(allx), max(ally)],
    'layers': [{k: v for k, v in layers[nm].items()} for nm in names],
    'labelLayers': lab_layers,
}
json.dump(meta, open(out + '/meta.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(dict(meta, labels=labels), open(out + '/qhtt_t4.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(labels, open(out + '/labels.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('fills', len(fills), 'lines', len(lines), 'labels', len(labels), 'layers', len(names))
print('bbox', meta['bbox'])
