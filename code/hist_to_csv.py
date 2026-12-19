import sys, struct, numpy as np
def load(path):
    a = np.fromfile(path, dtype=np.uint64)
    return a
if __name__ == "__main__":
    a = load(sys.argv[1])
    nz = np.nonzero(a)[0]
    print("s,count")
    for i in nz:
        print(int(i), int(a[i]))
