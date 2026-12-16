"""中文书面语到本地合成文本的回归测试，不加载声学模型。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.speech_split import SentenceSplitter
from app.services.tts_qwen import _utterances
from app.services.tts_zh import normalize_zh


@pytest.mark.parametrize("source, expected", [
    ("战绩3/2/16", "战绩三杠二杠十六"),
    ("３／２／１６的战绩", "三杠二杠十六的战绩"),
    ("3/2/16是我的生日", "一六年三月二日是我的生日"),
    ("比赛日期3/2/16战绩3/2/16", "比赛日期一六年三月二日战绩三杠二杠十六"),
    ("2024/02/29", "二零二四年二月二十九日"),
    ("日期2026.12.16", "日期二零二六年十二月十六日"),
    ("2026/03", "二零二六年三月"),
    ("日期2/30", "日期二斜杠三十"),
    ("日期3/2", "日期三月二日"),
    ("3/2/16", "三杠二杠十六"),
    ("计算3/2/16", "计算三除以二除以十六"),
    ("1/2+1/3=5/6", "二分之一加三分之一等于六分之五"),
    ("占3/4", "占四分之三"),
    ("19:30开局比分3:16", "十九点三十分开局比分三比十六"),
    ("血量100/200", "血量一百，上限两百"),
    ("胜率12.5%", "胜率百分之十二点五"),
    ("版本v1.2.3", "版本v一点二点三"),
    ("编号00123", "编号零零一二三"),
    ("电话13800138000", "电话幺三八零零幺三八零零零"),
    ("-3℃，20km/h，3.5kg，￥12.50", "负三摄氏度，每小时二十公里，三点五千克，十二点五零元"),
    ("今天，去银行吗？", "今天，去银行吗？"),
])
def test_readings(source, expected):
    assert normalize_zh(source) == expected


@pytest.mark.parametrize("source, spoken", [
    ("这局游戏里你的最终战绩是3/2/16。", "三杠二杠十六"),
    ("你还记不记得我的生日是3/2/16。", "一六年三月二日"),
    ("我家的电话号码是13800138000。", "幺三八零零幺三八零零零"),
    ("今晚我们要在非常熟悉的老地方见面时间是08:05。", "八点零五分"),
])
def test_stream_keeps_numeric_context(source, spoken):
    splitter = SentenceSplitter()
    segments = [part for char in source for part in splitter.feed(char)] + splitter.flush()
    assert "".join(segments) == source
    pieces = [p for segment in segments for p in _utterances(normalize_zh(segment))]
    assert any(spoken in p for p in pieces)
    assert all(len(p) <= 16 for p in pieces)

@pytest.mark.parametrize("raw, expected", [
    ("......  ，", ""),
    ("甲：乙；丙、丁~戊/己@庚—辛", "甲 乙 丙 丁 戊 己 庚 辛"),
    ("甲，乙。丙！丁？A,B.C!D?", "甲，乙。丙！丁？A,B.C!D?"),
    ("你好......再见", "你好 再见"),
    ("…… ⋯⋯ 。 。 。", ""),
    ("🌸 🥰 ❤️ ✨ 1️⃣", ""),
    ("<|im_end|>", ""),
    ("你好......  ，明天见！！！", "你好，明天见！"),
    ("……我想想⋯⋯嗯。。。", "我想想 嗯。"),
    ("他问：“真的吗？！”", "他问 真的吗？"),
    ("**你好**✨，世界！", "你好，世界！"),
    ("[你好](https://example.com)", "你好"),
    ("今天——天气☀️很好～", "今天 天气 很好"),
    ("这局战绩3/2/16......胜率53.6%", "这局战绩三杠二杠十六 胜率百分之五十三点六"),
    ("3.14，3×5=15", "三点一四，三乘五等于十五"),
])
def test_qwen_final_text(raw, expected):
    from app.services.tts_qwen import _speak_text
    assert _speak_text(raw) == expected


def test_only_symbols_skip_model(monkeypatch):
    from app.services import tts_qwen
    monkeypatch.setattr(tts_qwen, "_load_model", lambda *_: pytest.fail("unexpected model load"))
    assert not list(tts_qwen._stream_chunks("......  ，", "Vivian", "Chinese", "0.6b"))


def test_final_model_input(monkeypatch):
    from app.services import tts_qwen
    received = []
    monkeypatch.setattr(tts_qwen, "_load_model", lambda *_: object())

    def record(model, spoken, *args):
        received.append(spoken)
        return iter(())

    monkeypatch.setattr(tts_qwen, "_stream_one", record)
    list(tts_qwen._stream_chunks("✨你好......  ，**明天见**！！！", "Vivian", "Chinese", "0.6b"))
    assert received == ["你好，明天见！"]
    assert tts_qwen._speak_text("Don't... stop!", "English") == "Don t stop!"


def test_chat_does_not_invent_qwen_punctuation():
    splitter = SentenceSplitter(preserve_text=True)
    assert splitter.feed("我想想……再说吧......") + splitter.flush() == ["我想想……再说吧......"]
