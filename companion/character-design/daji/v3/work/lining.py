# Dress-only clearance, after capturing the separate undressed study.
def fit_underband(parts):
 import numpy as np
 p=next(r[2] for r in parts if r[0]=='Torso')
 x,y,z=p.T
 weight=np.exp(-((y-16.098)/.233)**4)*np.clip((-z-.715)/.483,0,1)*np.clip((1.42-abs(x))/.419,0,1)
 z+=.165*weight
if __name__=='__main__':
 from common import load,dump
 parts,bones=load('look.dat')
 fit_underband(parts)
 dump((parts,bones),'look.dat')
