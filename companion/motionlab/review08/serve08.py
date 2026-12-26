"""Loopback-only version 08 review, with its own records and port."""
from media08 import LIBRARY
from serve import room

room.LIBRARY = LIBRARY
room.PORT = 18308
room.FORMAT = 'xiaokeai-review-08'

if __name__=='__main__':
    room.main()
