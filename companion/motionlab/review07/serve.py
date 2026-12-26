"""Independent loopback viewer. Reuse the screening server in this process only."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('review_server_07', HERE.parent/'review06/serve.py')
room = importlib.util.module_from_spec(spec)
spec.loader.exec_module(room)
room.LIBRARY = HERE.parents[1]/'artifacts/标记动作复修-07'
room.FORMAT = 'xiaokeai-review-07'
room.PORT = 18307
room.TAGS = ['手势不清', '穿模', '重心不稳', '动作僵硬', '节奏突兀']


class ComparisonRoom(room.ScreeningRoom):
    def load(self):
        doc = super().load()
        if doc.get('current') not in self.catalog:
            doc['current'] = next(iter(self.catalog))
        return doc


room.ScreeningRoom = ComparisonRoom
if __name__ == '__main__':
    room.main()
