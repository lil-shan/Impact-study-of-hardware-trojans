import sys; sys.path.insert(0, '/home/shan/gem5/scripts'); from extract_stats import extract_recursive
data = extract_recursive('/home/shan/gem5/results/')
grouped = {}
for e in data:
    if 'timeseries' in e.get('directory', ''): continue
    m = e.get('mesh_size'); p = e.get('placement'); i = e.get('injection_rate'); l = e.get('avg_packet_latency', 0)
    if not m or not p or not i: continue
    if 'worst_case' in p: p = 'center'
    if i == 0.1:
        if m not in grouped: grouped[m] = {}
        if l > 0: grouped[m][p] = l
print('Mesh | Baseline Lat | Center Lat | Edge Lat')
for m in sorted(grouped.keys()):
    b = grouped[m].get('baseline', 0)
    c = grouped[m].get('center', 0)
    e = grouped[m].get('edge', 0)
    if b > 0:
        c_p = ((c-b)/b*100) if c>0 else 0
        e_p = ((e-b)/b*100) if e>0 else 0
        print(f'{m:>4} | {b:>12.1f} | {c:>10.1f} ({c_p:>+5.1f}%) | {e:>8.1f} ({e_p:>+5.1f}%)')
