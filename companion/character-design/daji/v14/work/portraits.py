"""Three unretouched head portraits at one scale and camera height."""
from pathlib import Path
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
for angle in (0,45,90):
 take('fullface'+str(angle),angle,4.62,824,1054,20.535,-.211,count=15)
