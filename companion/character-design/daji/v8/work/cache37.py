from original import *
M=source();P,B=prior()
for m in M:m[2][:]=(m[2]-[0,20.73,.435])*1.13+[0,20.46,-.283]
dump((M,B),'native.dat')
