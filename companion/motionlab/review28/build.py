"""Rebuild the isolated V28 review with the local PMX and both baselines.

Run with companion/backend/.venv/Scripts/python.exe. Requires the V09 review
outputs and the existing local front-end runtime. No pack is installed.
"""
from studio28 import keys,shoot
def main():
    # Capture the shoe geometry and the reference take before solving.
    shoot(['shipped','review'])
    from floor28 import choreograph
    for key in keys:
        choreograph(key)
    shoot(['new'],allframes=True)
    from publish import publish
    publish()
    from reel import reel
    reel()
if __name__=='__main__':main()
