import csv, sys
def load_a(path):
    a={}
    with open(path) as f:
        r=csv.reader(f); next(r)
        for row in r:
            a[int(row[0])]=(int(row[1]),int(row[2]),int(row[3]),int(row[4]),int(row[5]),
                            int(row[8]),int(row[9]),int(row[10]),int(row[11]))
    return a
def compare(k, apath, bpath):
    a=load_a(apath); bad=[]; n=0
    for line in open(bpath):
        p=line.split(); cfg=int(p[0])
        got=(int(p[1]),int(p[2]),int(p[3]),int(p[4]),int(p[5]),int(p[6]),int(p[7]),int(p[8]),int(p[9]))
        s_check=int(p[10]); bbox_ok=int(p[11]); n+=1
        if cfg not in a: bad.append((cfg,'missing')); continue
        if got!=a[cfg]: bad.append((cfg,'fields',got,a[cfg]))
        elif s_check!=got[1]: bad.append((cfg,'onset_recompute',s_check,got[1]))
        elif bbox_ok!=1: bad.append((cfg,'bbox_recompute'))
    print(f'k={k} configs={n} mismatches={len(bad)} {bad[:3]}')
if __name__=='__main__':
    compare(int(sys.argv[1]), sys.argv[2], sys.argv[3])
