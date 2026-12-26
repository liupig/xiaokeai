"""Loopback-only version 10 review, with its own records and port."""
from media10 import LIBRARY
from serve import room

room.LIBRARY = LIBRARY
room.PORT = 18310
room.FORMAT = 'xiaokeai-review-10'

if __name__=='__main__':
    room.main()
