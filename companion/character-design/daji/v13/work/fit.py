"""Stationary cameras for hair clearance and head-to-neck profile review."""
import sys
from pathlib import Path
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
for yaw in (-90,-56,-45,0,45,90):
 take('fit'+str(yaw),yaw,261/130,918,783,20.46-46.5/130,-(86 if abs(yaw)>=75 else 55 if yaw else 0)/130,count=8)
take('neck',90,3.18,768,816,19.77,-.42,count=10)
take('portrait3q',48,4.31,727,890,20.44,-.37,count=11)
take('portrait3r',-48,4.31,727,890,20.44,-.37,count=11)
