"""Rebuild the four V29 motions and local gallery without installing a pack.
Uses V09 timing, the V28 review bundle and the local PMX playback runtime.
"""
from sit import keys, plan, submit
from publish import publish
from reel import reel

def main():
    for key in keys:plan(key)
    submit(keys,full=True,check=True,queue=False)
    publish()
    reel()

if __name__=='__main__':main()
