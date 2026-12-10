"""每週鐵人新知「綜合結論＋建議」共用模組。

背景：舊的 section 五（generate_sport_summary_text 的 extractive fallback）
只是把每篇文章標題＋同一套 3 點摘要（多為 make_3_bullet_summary_zh 的
罐頭句）拼貼一次，使用者看到的等於重複內容，還有斷在半句話的片段。

新機制（2026-12-10 起）：
1. 每週由 agent 人工撰寫真正的綜合結論＋建議，寫入
   data/processed/weekly_synthesis/<YYYY>-W<ww>.json（每條含結論文字、
   建議文字、來源文章標題與原文連結）。本台 VM 沒有 Gemini API key，
   腳本無法自動呼叫 LLM 寫出此類結論——不要假裝它可以。
2. scripts/generate_articles_page.py 產生重點整理區時優先讀該 JSON；
   沒有 JSON 時，退回讀 MD 的 section 五，但先濾掉罐頭句與明顯斷句
   的片段；過濾後無實質內容就不顯示該區。
3. scripts/fetch_weekly_articles.py 下次抓新文章產生 MD 時，若該週
   已有綜合結論 JSON，section 五就用它，不用舊的標題拼貼覆蓋；
   若沒有 JSON，fallback 也要先濾掉罐頭句。

每週流程見 AGENTS.md「鐵人新知綜合結論＋建議（2026-12-10 起）」。
"""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parent.parent
# fetch_weekly_articles.py 另有 Windows 路徑 ROOT_DIR（C:\\Users\\...），
# 在該腳本內會再以該路徑補查一次；此處以腳本所在 repo 為準。
SYNTHESIS_DIR = SCRIPT_ROOT / "data" / "processed" / "weekly_synthesis"

# make_3_bullet_summary_zh 缺句時補的罐頭句，及 extractive fallback 的殘句。
CANNED_FRAGMENTS = (
    "提供鐵人三項選手在實務備賽",
    "分析來自",
    "針對鐵人三項運動員的",
    "閱讀全文",
    "閱讀完整文章",
    "深入探討",
    "首次出現",
    "首次出現在",
    "後乳酸凝膠",
    "後所羅門",
)

# 明顯斷句：結尾殘缺（刪節號、半句英文、孤字）。
TRUNCATED_ENDINGS = ("…", "...", "Alr", "This 3-", "This 3", "就是我們要")


def week_key(year: int, week_num: int) -> str:
    return f"{year}-W{week_num:02d}"


def synthesis_path(year: int, week_num: int, root: Path | None = None) -> Path:
    base = (Path(root) / "data" / "processed" / "weekly_synthesis") if root else SYNTHESIS_DIR
    return base / f"{week_key(year, week_num)}.json"


def load_synthesis(year: int, week_num: int, extra_roots: list[Path] | None = None) -> dict | None:
    """讀取該週綜合結論 JSON；找不到或格式錯誤回傳 None（呼叫端退回過濾版舊摘要）。"""
    candidates = [synthesis_path(year, week_num)]
    for r in extra_roots or []:
        candidates.append(synthesis_path(year, week_num, root=r))
    for path in candidates:
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"Warning: 無法讀取綜合結論檔 {path}: {e}")
            return None
        items = data.get("items") if isinstance(data, dict) else None
        if not items:
            print(f"Warning: 綜合結論檔 {path} 無實質條目，視為無資料。")
            return None
        return data
    return None


def is_canned_or_truncated(text: str) -> bool:
    """判斷一段文字是否為罐頭句或明顯斷句（應濾掉）。"""
    t = (text or "").strip()
    if not t:
        return True
    if any(frag in t for frag in CANNED_FRAGMENTS):
        return True
    if t.endswith(TRUNCATED_ENDINGS):
        return True
    # 過短、只剩標題殘片或孤字（如「3 秒的成績連續贏得冠軍；」這類被切斷的半句）
    if len(t) < 12:
        return True
    return False


def filter_summary_text(text: str) -> str:
    """過濾 MD section 五的舊摘要文字。

    寧嚴勿寬：extractive fallback 的條列行是多個分句以「；」拼成的複合行，
    只要其中任一分句是罐頭句、明顯斷句（結尾為刪節號、半句英文、孤數字、
    過短殘片），整行丟棄——因為該行已不可信。全部丟棄後回傳 ''，呼叫端
    就不顯示該區，而不是顯示殘句。
    """
    if not text:
        return ""
    kept: list[str] = []
    # section 五的條列是跨行的：「* **標題**：1. …；」換行接「2. …；」「3. …。」，
    # 必須以「整條目」為單位判斷，否則逐行看會漏掉藏在第 3 句的罐頭句。
    entries: list[list[str]] = []  # 每條目 = [首行, 續行, ...]；標題行單獨成項
    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            entries.append([line])
        elif stripped.startswith(("* ", "- ")):
            entries.append([line])
        elif re.match(r"^\d+[.、\)]", stripped) and entries and not entries[-1][0].strip().startswith("#"):
            entries[-1].append(line)
        else:
            entries.append([line])
    for entry in entries:
        first = entry[0].strip()
        if first.startswith("#"):
            kept.append(entry[0])  # 標題行先留著，最後若無實質內文再整段捨棄
            continue
        joined = " ".join(ln.strip() for ln in entry)
        if is_canned_or_truncated(joined):
            continue
        segments = [s.strip() for s in re.split(r"[；;]", joined) if s.strip()]
        bad = False
        for seg in segments:
            seg_clean = re.sub(r"^[\*\-\d\.、\)\s]+", "", seg).strip()
            if is_canned_or_truncated(seg):
                bad = True
                break
            # 分句結尾是孤數字／孤字母（如「…以 70」「Alr」）＝被切斷的半句
            if re.search(r"[0-9A-Za-z]$", seg_clean) and len(seg_clean) < 60:
                bad = True
                break
            if len(seg_clean) < 12:
                bad = True
                break
        if bad:
            continue
        kept.extend(entry)
    out = "\n".join(kept).strip()
    # 過濾後若只剩標題行（## / ###），視為無實質內容。
    body = [ln for ln in out.split("\n") if ln.strip() and not ln.strip().startswith("#")]
    if not any(len(ln.strip()) > 20 for ln in body):
        return ""
    return out


def _format_source_html(s: dict) -> str:
    """單一來源 → HTML <li>。kind == "video" 的來源加 🎬 示範影片標示與 note 說明。"""
    meta_parts = [p for p in (s.get("source", ""), s.get("date", "")) if p]
    meta = f"（{'，'.join(escape(p) for p in meta_parts)}）" if meta_parts else ""
    label = escape(s.get("title", ""))
    if s.get("kind") == "video":
        label = f"🎬 示範影片：{label}"
    note = (
        f"<div style='color:#475569; margin-top:2px;'>{escape(s.get('note', ''))}</div>"
        if s.get("note")
        else ""
    )
    return (
        f"<li><a href=\"{escape(s.get('url', ''), quote=True)}\" target=\"_blank\" "
        f"class=\"ext-link\">{label} ↗</a>{meta}{note}</li>"
    )


def _format_source_md(s: dict) -> str:
    """單一來源 → MD 連結文字。kind == "video" 的來源加 🎬 示範影片標示與 note 說明。"""
    base = f"[{s.get('title', '')}]({s.get('url', '')})"
    if s.get("kind") == "video":
        base = f"🎬 示範影片：{base}"
    if s.get("note"):
        base += f"（{s.get('note')}）"
    return base


def synthesis_to_markdown(data: dict) -> str:
    """綜合結論 JSON → MD section 五全文（供中文版 MD 檔使用）。"""
    lines = ["## 五、 當週各項運動新知綜合整理重點\n"]
    lines.append(
        "> 本區為人工撰寫的每週綜合結論＋建議（核對原文後整理），"
        "不是各篇文章 3 點摘要的重貼。每條結論與建議皆有實際文章依據，"
        "來源附原文連結。\n"
    )
    for idx, item in enumerate(data.get("items", []), 1):
        lines.append(f"### {idx}. {item.get('title', '')}\n")
        lines.append(f"**結論：**{item.get('conclusion', '')}\n")
        if item.get("recommendation"):
            lines.append(f"**建議：**{item.get('recommendation', '')}\n")
        sources = item.get("sources", [])
        if sources:
            src_lines = [_format_source_md(s) for s in sources]
            lines.append(f"**來源：**{'；'.join(src_lines)}\n")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def synthesis_to_html(data: dict) -> str:
    """綜合結論 JSON → 文章頁 summary-box 內 HTML（結論＋建議分開呈現）。"""
    parts: list[str] = [
        "<p style='color:#475569; font-size:0.88rem; margin-bottom:14px;'>"
        "本區為人工撰寫的每週綜合結論＋建議（核對原文後整理），不是各篇文章 "
        "3 點摘要的重貼。每條結論與建議皆有實際文章依據。</p>"
    ]
    for idx, item in enumerate(data.get("items", []), 1):
        src_html = ""
        sources = item.get("sources", [])
        if sources:
            links = "".join(_format_source_html(s) for s in sources)
            src_html = f"<div style='font-size:0.85rem; color:#475569; margin-top:6px;'>來源：<ul style='margin:4px 0 0 18px;'>{links}</ul></div>"
        rec = item.get("recommendation", "")
        rec_html = (
            f"<div style='margin-top:8px;'><strong style='color:#059669;'>✅ 建議：</strong>"
            f"<span style='color:#0F172A;'>{escape(rec)}</span></div>"
            if rec else ""
        )
        parts.append(
            f"<div style='margin-bottom:18px; padding-bottom:14px; "
            f"border-bottom:1px solid #E2E8F0;'>"
            f"<h3 style='color:#0284C7; margin-bottom:6px;'>{idx}. {escape(item.get('title', ''))}</h3>"
            f"<div><strong style='color:#0F172A;'>結論：</strong>"
            f"<span style='color:#0F172A;'>{escape(item.get('conclusion', ''))}</span></div>"
            f"{rec_html}{src_html}</div>"
        )
    return "\n".join(parts)
