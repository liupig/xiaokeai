"""Local screening room with its own records, independent of previous packs."""
from pathlib import Path
import importlib.util

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('local_review', HERE.parent / 'review06/serve.py')
room = importlib.util.module_from_spec(spec)
spec.loader.exec_module(room)
room.LIBRARY = HERE.parents[1] / 'artifacts/舞蹈动作取样-11'
room.FORMAT = 'xiaokeai-dance-study-11'
room.PORT = 18311
room.TAGS = ['想重做', '略过']


class StudyRoom(room.ScreeningRoom):
    def __init__(self, port, record_dir):
        super().__init__(port, record_dir)
        for clip in self.catalog.values():
            alt = (room.LIBRARY / clip['alt']).resolve()
            if alt.suffix != '.mp4' or not alt.is_relative_to(room.LIBRARY.resolve()):
                raise ValueError('Invalid second angle')
            self.media['/' + clip['alt']] = alt

    def load(self):
        result = super().load()
        if result.get('current') not in self.catalog:
            result['current'] = next(iter(self.catalog))
        return result


room.ScreeningRoom = StudyRoom
if __name__ == '__main__':
    room.main()
