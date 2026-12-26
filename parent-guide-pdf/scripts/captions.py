"""Normalize a local caption file. Never fetch media or infer timings."""
import argparse
import json
import re
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def stamp(s):
    parts = s.replace(",", ".").split(":")
    h, m, sec = (["0"] + parts)[-3:]
    a, ms = sec.split(".")
    check(int(m) < 60 and int(a) < 60, "时间格式错误")
    return ((int(h)*60 + int(m))*60 + int(a))*1000 + int(ms)


def normalize(path, expected=None):
    kind = path.suffix.lower()
    check(kind in (".json", ".srt", ".vtt", ".txt"), "不支持此格式")
    text = path.read_text(encoding="utf-8-sig").strip()
    check(text, "空字幕")
    out = {"language": "unknown", "segments": []}
    rows = out["segments"]

    def add(key, start, end, body):
        check(isinstance(body, str) and body.strip(), "空字幕段")
        if start is not None:
            check(0 <= start < end, "时间范围无效")
            check(not rows or start >= rows[-1]["startMs"], "字幕顺序异常")
        rows.append(dict(index=key, startMs=start, endMs=end, text=" ".join(body.split())))

    if kind == ".json":
        raw = json.loads(text)
        check(isinstance(raw, dict) and isinstance(raw.get("segments"), list), "需要字幕结果对象")
        check(not raw.get("status") or raw["status"] == "COMPLETED", "运行未成功")
        vid = raw.get("videoId", "")
        check(isinstance(vid, str) and re.fullmatch(r"[A-Za-z0-9_-]{0,64}", vid), "视频 ID 异常")
        check(not expected or expected == vid, "目标 ID 不匹配")
        out["videoId"] = vid
        lang = raw.get("language") or "unknown"
        check(isinstance(lang, str) and re.fullmatch(r"[\w-]{1,32}", lang), "语言字段异常")
        out["language"] = lang
        for i, part in enumerate(raw["segments"]):
            start, duration = part["startMs"], part["durationMs"]
            check(type(start) is int and type(duration) is int, "需要整数毫秒")
            add(i, start, start+duration, part["text"])
    elif kind == ".txt":
        check(not expected and "-->" not in text, "请确认文本格式和来源")
        for i, line in enumerate(text.splitlines()):
            if line.strip():
                add(i, None, None, line)
    else:
        check(not expected, "仅 JSON 可核对 ID")
        t = r"((?:\d{2,}:)?\d{2}:\d{2}[.,]\d{3})"
        for i, block in enumerate(re.split(r"\n[ \t]*\n+", text)):
            lines = block.strip().splitlines()
            if not lines:
                continue
            if kind == ".vtt" and lines[0].split()[0] in {"WEBVTT","NOTE","STYLE","REGION"}:
                check("-->" not in block, "VTT 头和字幕间缺空行")
                continue
            k = 0 if "-->" in lines[0] else 1
            m = re.fullmatch(t+r"\s*-->\s*"+t+r"(?:\s+.*)?", lines[k])
            check(m and block.count("-->") == 1, "无法确认时间码")
            add(i, stamp(m[1]), stamp(m[2]), " ".join(lines[k+1:]))
            if k:
                rows[-1]["cue"] = lines[0]
    check(any(re.search(r"\w", re.sub(r"\[[^]]*\]|<[^>]+>", "", r["text"])) for r in rows), "无可用讲话片段")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("destination", type=Path)
    ap.add_argument("--expect-id")
    args = ap.parse_args()
    try:
        data = normalize(args.source, args.expect_id)
        with args.destination.open("x", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(len(data["segments"]), "段")
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        ap.error("无法规范化，检查输入、时间码、视频 ID 和输出重名。错误类型 " + type(exc).__name__)
