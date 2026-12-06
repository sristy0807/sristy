import sys, json, numpy as np
db=np.load(sys.argv[1]); step=0.05
from scipy.ndimage import uniform_filter1d, minimum_filter1d
s=uniform_filter1d(db,3)
floor=uniform_filter1d(minimum_filter1d(s,61),61)   # local music/room floor
on = s > np.maximum(floor+7, -26)
segs=[];i=0;n=len(s)
while i<n:
    if on[i]:
        j=i
        while j<n and on[j]: j+=1
        segs.append([i*step,j*step]); i=j
    else: i+=1
m=[]
for a in segs:
    if m and a[0]-m[-1][1]<0.35: m[-1][1]=a[1]
    else: m.append(a)
m=[a for a in m if a[1]-a[0]>=0.3]
for k,a in enumerate(m): print(k, f"{a[0]:6.2f}-{a[1]:6.2f} ({a[1]-a[0]:.2f})")
json.dump(m,open(sys.argv[2],'w'))
