"""Load authored English quest translations and helper formatters.

Author source files live in tools/quests/en_us/:
- meta.json: groups, era headers, chapter titles/subtitles, section labels, templates
- stage0_1.json, stage2.json, stage3_a.json, stage3_b.json, guides.json: quest titles/text
"""
import json
from pathlib import Path
import re

EN_DIR = Path(__file__).resolve().parent / "en_us"
SHARDS = ("stage0_1.json", "stage2.json", "stage3_a.json", "stage3_b.json", "guides.json")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
SECTION_NUM_RE = re.compile(r"^(\d{2}  )(.*)$")
AMP_RE = re.compile(r"(?<!\\)&(?!#[0-9A-Fa-f]{6})")


def escape_ftbq(value):
    """Escape literal '&' for FTB Library's TextComponentParser (preserve &#RRGGBB)."""
    if isinstance(value, str):
        return AMP_RE.sub(r"\\&", value)
    if isinstance(value, list):
        return [AMP_RE.sub(r"\\&", line) for line in value]
    return value


class EnglishBundle:
    def __init__(self, meta: dict, quests: dict):
        self.meta = meta
        self.quests = quests
        self.strip_prefixes = tuple(meta["observe_strip_prefixes"])

    def group_title(self, prefix: str) -> str:
        return self.meta["groups"][prefix]

    def page_title(self, key: str) -> str:
        return self.meta["pages"][key]["title"]

    def page_subtitle(self, key: str) -> str:
        return self.meta["pages"][key]["subtitle"]

    def image_title(self, page_key: str, zh_title: str, dest: str | None, zh_page_title: str) -> str:
        if dest is not None:
            return self.page_title(dest)
        era_headers = {
            "Ⅰ　地面时代": self.meta["era_headers"][0],
            "Ⅱ　发射时代": self.meta["era_headers"][1],
            "Ⅲ　深空时代": self.meta["era_headers"][2],
            "实用指南": self.meta["guides_header"],
        }
        if zh_title in era_headers:
            return era_headers[zh_title]
        if zh_title == zh_page_title:
            return self.page_title(page_key)
        m = SECTION_NUM_RE.match(zh_title)
        if m:
            prefix, base = m.group(1), m.group(2)
            if base not in self.meta["sections"]:
                raise KeyError(f"Missing English section label for {base!r} on page {page_key}")
            return prefix + self.meta["sections"][base]
        if zh_title in self.meta["sections"]:
            return self.meta["sections"][zh_title]
        raise KeyError(f"Missing English image title for {zh_title!r} on page {page_key}")

    def quest_title(self, quest_id: str) -> str:
        entry = self.quests.get(quest_id)
        if not entry or "title" not in entry:
            raise KeyError(f"Missing English title for quest {quest_id}")
        return entry["title"]

    def quest_text(self, quest_id: str, zh_lines: list[str]) -> list[str]:
        entry = self.quests.get(quest_id)
        if not entry or "text" not in entry:
            raise KeyError(f"Missing English text for quest {quest_id}")
        lines = entry["text"]
        if not isinstance(lines, list) or len(lines) != len(zh_lines):
            raise ValueError(f"Paragraph count mismatch for quest {quest_id}: en={len(lines)} zh={len(zh_lines)}")
        return lines

    def machine_name(self, quest_id: str) -> str:
        title = self.quest_title(quest_id)
        for prefix in self.strip_prefixes:
            if title.startswith(prefix):
                name = title[len(prefix):].strip()
                if name:
                    return name
        raise ValueError(f"Observe quest title missing expected prefix {self.strip_prefixes}: {quest_id} -> {title!r}")

    def observe_title(self, quest_id: str) -> str:
        return self.meta["observe_fmt"].format(name=self.machine_name(quest_id))

    def model_hint_title(self, quest_id: str) -> str:
        return self.meta["model_hint_fmt"].format(name=self.machine_name(quest_id))

    def reward_table_title(self, code: str) -> str:
        fixed = self.meta.get("reward_tables", {})
        if code in fixed:
            return fixed[code]
        stage, tier, variant = int(code[5]), int(code[13]), int(code[10:13], 16)
        suffix = f" #{variant + 1}" if variant else ""
        return self.meta["reward_table_fmt"].format(
            stage=self.meta["stages"][str(stage)],
            tier=self.meta["tiers"][str(tier)],
            suffix=suffix,
        )


def load(en_dir: Path = EN_DIR) -> EnglishBundle:
    meta_path = en_dir / "meta.json"
    if not meta_path.is_file():
        raise FileNotFoundError(f"Missing English quest metadata: {meta_path}")
    meta = json.loads(meta_path.read_text("utf8"))
    quests = {}
    for name in SHARDS:
        shard_path = en_dir / name
        if not shard_path.is_file():
            raise FileNotFoundError(f"Missing English quest shard: {shard_path}")
        data = json.loads(shard_path.read_text("utf8"))
        for qid, entry in data.items():
            if qid in quests:
                raise ValueError(f"Duplicate quest ID {qid} across English shards ({name})")
            quests[qid] = entry
    return EnglishBundle(meta, quests)


def validate_pair(zh_text: dict, en_text: dict) -> None:
    zh_keys = set(zh_text)
    en_keys = set(en_text)
    if zh_keys != en_keys:
        missing = sorted(zh_keys - en_keys)[:10]
        extra = sorted(en_keys - zh_keys)[:10]
        raise ValueError(f"English locale key mismatch: missing={missing} extra={extra}")
    for key, zh_val in zh_text.items():
        en_val = en_text[key]
        if type(zh_val) is not type(en_val):
            raise ValueError(f"English locale type mismatch for {key}")
        if isinstance(en_val, str):
            if not en_val.strip() or en_val != en_val.strip():
                raise ValueError(f"Blank or untrimmed English value for {key}: {en_val!r}")
            if CJK_RE.search(en_val):
                raise ValueError(f"CJK character found in English value for {key}: {en_val!r}")
            if AMP_RE.search(en_val):
                raise ValueError(f"Unescaped '&' found in English value for {key}: {en_val!r}")
        elif isinstance(en_val, list):
            if len(en_val) != len(zh_val) or not all(isinstance(x, str) and x.strip() for x in en_val):
                raise ValueError(f"Invalid English text list for {key}")
            for line in en_val:
                if CJK_RE.search(line):
                    raise ValueError(f"CJK character found in English list for {key}: {line!r}")
                if AMP_RE.search(line):
                    raise ValueError(f"Unescaped '&' found in English list for {key}: {line!r}")
