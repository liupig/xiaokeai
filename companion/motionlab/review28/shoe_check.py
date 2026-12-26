from floor28 import *
def contact(z,w,s):
    other='左' if s=='右' else '右'
    a=z[other+'足首'];k=z[other+'ひざ'];u=k-a
    out=[]
    for f in range(len(a)):
        d=w[s+'足首'][f].apply(hulls[s])+z[s+'足首'][f]-a[f]
        v=np.clip(d@u[f]/(u[f]@u[f]),0,1)
        out.append(np.min(norm(d-v[:,None]*u[f])))
    return np.array(out)
def inspect(k):
    q,p,_=readmotion(k);z,w=positions(q,p)
    for s in sides:
        d=contact(z,w,s)
        print(k,s,round(d.min()*1000),d.argmin(),z[s+'ひざ'][112].round(3),z[s+'足首'][112].round(3))
if __name__=='__main__':
    for k in keys:choreograph(k);inspect(k)