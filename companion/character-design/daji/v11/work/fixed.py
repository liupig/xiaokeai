import sys
from pathlib import Path
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
take('fixedside',90,261/130,918,783,20.46-46.5/130,-86/130,count=14)
take('fixed75',75,261/130,918,783,20.46-46.5/130,-86/130,count=12)
take('fixed45',45,261/130,918,783,20.46-46.5/130,-55/130,count=14)
take('fixed0',0,261/130,918,783,20.46-46.5/130,0,count=14)
