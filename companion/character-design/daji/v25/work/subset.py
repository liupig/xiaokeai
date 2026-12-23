from measure import *
def subset(A,B,tag):
 dump(([r for r in A if r[0].startswith(('02 Face','Face_','Eye_','Torso'))],B),'temp/'+tag+'.dat')
if __name__=='__main__':subset(*source('v24'),'v24')
