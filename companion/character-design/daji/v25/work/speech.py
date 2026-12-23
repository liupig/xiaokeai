"""Keep the extrema of the three pinched speech shapes inside their smooth range."""
def relax(parts):
 for r in parts:
  if not (r[0]=='Face_' or r[0].startswith('Face_Mouth') or r[0].startswith('02 Face·Tide')):continue
  for k,scale in [('い',.88),('え',.88),('お',.80)]:
   if k in r[7]:
    idx,d=r[7][k]
    r[7][k]=(idx,d*scale)
if __name__=='__main__':
 from subset import *
 A,B=load('look.dat');relax(A);subset(A,B,'test')
