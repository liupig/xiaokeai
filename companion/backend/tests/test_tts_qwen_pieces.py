"""长句要在流式解码撕开之前切开。不加载模型。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.tts_qwen import _float_torn, _token_cap, _utterances  # noqa: E402


def test_a_long_chinese_line_stays_inside_the_clean_window():
    line = "我不信这一手，两张少女你也敢跟，枪在我这儿。"
    parts = _utterances(line)
    assert parts
    assert "".join(parts) == line
    assert all(len(part) <= 16 for part in parts)
    assert all(_token_cap(part) <= 36 for part in parts)


def test_english_is_cut_on_words():
    line = "I do not believe this hand, and the gun is still mine tonight friend."
    parts = _utterances(line)
    assert " ".join(parts) == line
    assert all(len(part) <= 48 for part in parts)
    assert all(_token_cap(part) <= 36 for part in parts)


def test_full_scale_tearing_is_not_a_normal_vowel():
    vowel = (np.sin(np.linspace(0, 40, 8000)) * 0.4).astype(np.float32)
    torn = np.zeros(8000, dtype=np.float32)
    torn[::2] = 0.98
    torn[1::2] = -0.98
    assert not _float_torn(vowel)
    assert _float_torn(torn)

def test_chinese_word_crossing_local_limits_stays_whole():
    from app.services.speech_split import SentenceSplitter

    for prefix in ("今天下班以后我想去附近超市买些", "今天下班以后我想去附近超市给你买一些"):
        line = prefix + "巧克力蛋糕一起吃吧。"
        splitter = SentenceSplitter()
        streamed = [part for char in line for part in splitter.feed(char)] + splitter.flush()
        for parts in (streamed, _utterances(line)):
            assert "".join(parts) == line
            assert any("巧克力" in part for part in parts)
        assert all(len(part) <= 16 for part in _utterances(line))


def test_stream_does_not_repeat_an_unfinished_long_word():
    from app.services.speech_split import SentenceSplitter

    line = "abcdefghijklmnopqrstuvwxyz1234567890"
    splitter = SentenceSplitter()
    assert [part for char in line for part in splitter.feed(char)] + splitter.flush() == [line]


def test_korean_final_model_inputs_keep_words(monkeypatch):
    import asyncio
    from app.locale_pack import set_reply
    from app.services import duplex, tts_qwen

    received = []
    monkeypatch.setattr(tts_qwen, "_load_model", lambda *_: object())

    def record(model, spoken, *args):
        received.append(spoken)
        return iter(())

    monkeypatch.setattr(tts_qwen, "_stream_one", record)

    async def run(text):
        set_reply("ko")

        async def source():
            for char in text:
                yield {"type": "text", "delta": char}
            yield {"type": "done", "full_text": text}

        async for event in duplex.annotate_stream(source(), delayed_sec=0):
            if event["type"] == "speech":
                list(tts_qwen._stream_chunks(event["tts_text"], "Sohee", "Korean", "0.6b"))

    for text in (
        "따뜻한 차를 마시고 조금 쉬어. 내가 옆에 있을게.",
        "오늘은 집에 일찍 들어와서 따뜻한 차를 마셨어.",
        "지금 이 숫자를 기억해 줘 3.5도야.",
        "오늘 점심에는 따뜻한 국수를 먹었고 창밖을 보면서 네 생각을 했는데 저녁에는 같이 영화를 보면 정말 좋을 것 같아",
    ):
        received.clear()
        asyncio.run(run(text))
        assert " ".join(received) == text
        assert all(len(part) <= 16 for part in received)

    long_word = "가" * 35
    parts = _utterances(long_word, "Korean")
    assert "".join(parts) == long_word
    assert all(len(part) <= 16 for part in parts)


def test_qwen_keeps_katakana_and_versions_within_window():
    from app.services.tts_qwen import _speak_text

    for language, text, token in (
        ("Japanese", "明日みんなで遊びに行く場所はディズニーランドです。", "ディズニーランド"),
        ("Japanese", "今日の午後は駅前の新しいスーパーマーケットで買い物をします。", "スーパーマーケット"),
        ("Korean", "가" * 14 + "3.5도야.", "3.5"),
        ("Chinese", "今天我们想和你一起好好聊一聊V1.2.3的事情。", "V一点二点三"),
    ):
        clean = _speak_text(text, language)
        pieces = _utterances(clean, language)
        assert "".join(pieces) == clean
        assert all(len(piece) <= 16 for piece in pieces)
        assert any(token in piece for piece in pieces)


def test_short_cjk_phrases_survive_chat_and_synthesis():
    from app.services.speech_split import SentenceSplitter
    from app.services.tts_qwen import _speak_text, qwen_language

    cases = (
        ("ko", "오늘은정말피곤했구나따뜻한차를마시고조금쉬어.", "따뜻한차를마시고"),
        ("ko", "오늘은날씨가좋으니까같이산책하러가자." * 3, "같이산책하러가자"),
        ("zh", "今天我们主要讨论的是自然语言处理技术。", "自然语言处理技术"),
        ("zh", "今天我们想和你一起好好聊一聊自动驾驶的事情。", "自动驾驶"),
        ("zh", "明天我们一起去上海迪士尼乐园玩吧。", "上海迪士尼乐园"),
        ("ja", "今度の会議の会場は東京国際展示場です。", "東京国際展示場"),
        ("ja", "これは最近開発された自然言語処理技術です。", "自然言語処理技術"),
    )
    for lang, text, phrase in cases:
        language = qwen_language(lang)
        for step in (1, 3, len(text)):
            sp = SentenceSplitter(lang, preserve_text=True)
            sent = [p for i in range(0, len(text), step) for p in sp.feed(text[i:i + step])]
            sent.extend(sp.flush())
            chunks = [p for s in sent for p in _utterances(_speak_text(s, language), language)]
            assert "".join(chunks) == text
            assert sum(p.count(phrase) for p in chunks) == text.count(phrase)
            assert all(0 < len(p) <= 16 and _token_cap(p, language) <= 36 for p in chunks)


def test_unspaced_korean_stays_bounded_without_punctuation():
    from app.services.speech_split import SentenceSplitter

    text = "오늘은정말피곤했구나따뜻한차를마시고조금쉬어" * 4
    sp = SentenceSplitter("ko")
    spoken = [p for ch in text for p in sp.feed(ch)] + sp.flush()
    assert len(spoken) > 1
    parts = [p for s in spoken for p in _utterances(s, "Korean")]
    assert "".join(parts) == text
    assert sum(p.count("마시고") for p in parts) == 4
    assert all(0 < len(p) <= 16 for p in parts)
