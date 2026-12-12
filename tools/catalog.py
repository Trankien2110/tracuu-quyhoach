"""Ghi (hoặc thay) một lớp vào data/layers.json. python3 catalog.py LAYERS.json ID TEN INDEX.json META.json KHOA(0/1)"""
import json, sys, os
cat_f, lid, name, idx_f, meta_f, lock = sys.argv[1:7]
cat = json.load(open(cat_f, encoding='utf-8')); i = json.load(open(idx_f)); m = json.load(open(meta_f, encoding='utf-8'))
e = {'id': lid, 'name': name, 'sub': ('Từ bản vẽ ' + m['src'] + ' · ' if m.get('src') else '') + 'thêm bằng tools/them_lop.sh', 'group': 'Lớp thêm',
     'kind': 'vec', 'lw': 'kml', 'enc': lock == '1', 'op': 0.8, 'pz': i['pz'], 'packs': i['packs'], 'z0': i['z0'], 'z1': i['z1'], 'bbox': m['bbox']}
cat['layers'] = [x for x in cat['layers'] if x['id'] != lid] + [e]
json.dump(cat, open(cat_f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0); os.remove(idx_f)
print('Đã ghi lớp', lid, '·', name, '·', len(i['packs']), 'gói')
