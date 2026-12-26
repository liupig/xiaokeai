"""Loopback-only version 09 review, with its own records and port."""
from media09 import LIBRARY
from serve import room

room.LIBRARY = LIBRARY
room.PORT = 18309
room.FORMAT = 'xiaokeai-review-09'

if __name__=='__main__':
    room.main()
