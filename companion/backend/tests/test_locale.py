"""对话语言：整句才切换，口令跟语言包，英文分句不按 20 个字切。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.locale_pack import LangRe, detect_script, set_reply  # noqa: E402
from app.services.speech_split import SentenceSplitter  # noqa: E402


def test_detect_script_needs_a_whole_sentence():
    assert detect_script("你好呀今天过得怎么样") == "zh-CN"
    assert detect_script("hello there friend") == "en"
    assert detect_script("今日はいい天気だね") == "ja"
    assert detect_script("오늘 날씨가 정말 좋네요") == "ko"
    assert detect_script("ok") is None
    assert detect_script("stop") is None
    mixed = detect_script("这个 VRM 模型好看")
    assert mixed != "en"


def test_zh_draw_and_en_commands():
    set_reply("zh-CN")
    assert LangRe("tarot.one").search("抽一张")
    assert LangRe("tarot.hint").search("抽一张")
    set_reply("en")
    assert LangRe("ingress.cut").search("please stop")
    assert LangRe("roleplay.enter").search("be a teacher")
    assert LangRe("roleplay.exit").search("stop roleplay")
    assert LangRe("classify.dance").search("another dance")
    assert LangRe("tarot.one").search("draw a card")
    set_reply("ko")
    assert LangRe("tarot.one").search("한 장 뽑아")
    assert LangRe("classify.dance").search("춤춰 줘")
    assert LangRe("roleplay.exit").search("롤플레이 그만")
    set_reply("zh-CN")


def test_english_split_keeps_words():
    sp = SentenceSplitter("en")
    text = "This is a reasonably long English sentence without any period in it at all"
    parts = sp.feed(text)
    blob = " ".join(parts)
    assert "reasonab" not in blob
    full = (blob + " " + " ".join(sp.flush())).strip()
    assert "reasonably" in full
    assert "sentence" in full


def _stream(lang: str, text: str, step: int = 3) -> list[str]:
    sp = SentenceSplitter(lang)
    out: list[str] = []
    for i in range(0, len(text), step):
        out.extend(sp.feed(text[i:i + step]))
    return [s.strip() for s in out + sp.flush()]


def test_korean_split_at_period():
    text = "오늘은 정말 피곤했구나. 따뜻한 차를 마시고 조금 쉬어. 내가 옆에 있을게. 내일은 3.5도래."
    for step in (1, 3, len(text)):
        assert _stream("ko", text, step) == [
            "오늘은 정말 피곤했구나.",
            "따뜻한 차를 마시고 조금 쉬어.",
            "내가 옆에 있을게.",
            "내일은 3.5도래.",
        ]


def test_korean_long_sentence_keeps_words():
    text = "오늘 점심에는 따뜻한 국수를 먹었고 창밖을 보면서 네 생각을 했는데 저녁에는 같이 영화를 보면 정말 좋을 것 같아"
    parts = _stream("ko", text)
    assert len(parts) > 1
    assert " ".join(parts) == text


def test_japanese_split_unchanged():
    assert _stream("ja", "今日はいい天気だね。散歩に行こうよ！") == ["今日はいい天気だね。", "散歩に行こうよ！"]
    assert _stream("ja", "あ" * 60) == ["あ" * 40, "あ" * 20]


def test_korean_numeric_ends_and_chunk_boundaries():
    text = "정답은 42. 지금 점수는 3.5. 다음 문제야."
    for step in range(1, len(text) + 1):
        assert _stream("ko-KR", text, step) == ["정답은 42.", "지금 점수는 3.5.", "다음 문제야."]
    sp = SentenceSplitter("ko")
    assert sp.feed("기온은 3.") == []
    assert sp.feed("5도야.") == []
    assert sp.feed(" ") == ["기온은 3.5도야."]
    assert sp.flush() == []


def test_korean_quote_and_adjacent_sentences():
    text = "“다음에 봐.” 안녕.잘 가."
    for step in (1, 3, len(text)):
        assert _stream("ko", text, step) == ["“다음에 봐.”", "안녕.", "잘 가."]


def test_korean_long_sentence_uses_available_whitespace():
    for sep in (" ", "\t", "\u3000"):
        text = "가" * 18 + sep + "나" * 24 + sep + "다" * 10
        for step in (1, 3, len(text)):
            assert _stream("ko", text, step) == ["가" * 18, "나" * 24 + sep + "다" * 10]
    assert _stream("ko", "가" * 42 + " 다음 단어도 있어요") == ["가" * 42, "다음 단어도 있어요"]


def test_japanese_mixed_text_preserves_previous_boundaries():
    assert _stream("ja", "Mr. Tanakaです。よろしく。") == ["Mr. Tanakaです。", "よろしく。"]
    text = "あ" * 30 + " " + "い" * 29
    assert _stream("ja", text) == [text[:40], text[40:]]


def test_latin_and_cyrillic_periods_need_lookahead():
    for lang, first, second in (
        ("en", "It costs 3.5 dollars.", "Try v1.2.3 at example.com."),
        ("ru", "Сегодня 3.5 градуса.", "Версия v1.2.3 уже на example.com."),
    ):
        text = first + " " + second
        for i in range(1, len(text)):
            sp = SentenceSplitter(lang)
            assert sp.feed(text[:i]) + sp.feed(text[i:]) + sp.flush() == [first, second]
        assert _stream(lang, text, 1) == [first, second]
        sp = SentenceSplitter(lang)
        assert sp.feed(first) == []
        assert sp.feed(" ") == [first]
        assert sp.feed(second) + sp.flush() == [second]


def test_long_stream_preserves_space_before_next_delta():
    for lang, head, tail in (("en", "go", "home."), ("ru", "к", "врачу.")):
        prefix = "word " * 22 + head + " "
        sp = SentenceSplitter(lang)
        parts = sp.feed(prefix) + sp.feed(tail) + sp.flush()
        assert " ".join(parts) == prefix + tail


def test_stream_hard_limit_preserves_short_script_runs():
    for lang, token in (("ja", "ディズニーランド"), ("ja", "ChatGPT"), ("ko", "3.5")):
        for offset in range(1, len(token)):
            text = ("あ" if lang == "ja" else "가") * (40 - offset) + token + "あ" * 16
            for step in (1, 3, len(text)):
                parts = _stream(lang, text, step)
                assert "".join(parts) == text
                assert any(token in p for p in parts), (lang, token, parts)
