"""Exercise file routing and mark persistence without touching user annotations."""
from pathlib import Path
import tempfile,json,hashlib
import serve26 as app
def main():
    with tempfile.TemporaryDirectory() as tmp,app.DanceRoom(0,Path(tmp)) as server:
        assert len(server.catalog)==34 and len(server.media)==31
        assert all(f.is_file() for f in [*server.media.values(),*server.files.values(),*server.statics.values()])
        doc={'format':app.room.FORMAT,'current':'023','entries':{'023':dict(seen=True,flagged=True,atSec=31.46,tags=['转臂'],marks=[dict(frame=944,tag='转臂',angle='side',focus='chest',mode='rough',note='test')])}}
        server.apply(doc)
        data=server.load()
        mark=data['entries']['023']['marks'][0]
        assert mark['frame']==944 and mark['focus']=='chest' and mark['mode']=='rough'
        for k in ['wrong-format','out-of-range']:
            try:
                if k=='wrong-format':server.apply(dict(doc,format='xiaokeai-dance-25'))
                else:
                    doc['entries']['023']['marks'][0]['frame']=99999
                    server.apply(doc)
            except ValueError:pass
            else:raise AssertionError(k)
        assert server.load()==data
        for key,c in server.catalog.items():
            assert hashlib.sha256(server.statics[f'/motions/{key}.vmd'].read_bytes()).hexdigest()==c['hash']
            if c['video']:assert server.statics[f'/tracks/source{key}.bin'].stat().st_size==390*(c['frames']+1)
        print('All media exist. Marks and boundary checks passed in a temporary directory.')
if __name__=='__main__':main()
