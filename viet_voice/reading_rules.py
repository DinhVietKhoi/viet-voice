from __future__ import annotations

import re
import unicodedata

DIGITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")
SCALES = ("", " nghìn", " triệu", " tỷ")
ABBREVIATIONS = {
    "TP.HCM": "Thành phố Hồ Chí Minh", "TP HCM": "Thành phố Hồ Chí Minh", "TPHCM": "Thành phố Hồ Chí Minh",
    "UBND": "Ủy ban nhân dân", "HĐND": "Hội đồng nhân dân", "CSGT": "cảnh sát giao thông",
    "PCCC": "phòng cháy chữa cháy", "THPT": "trung học phổ thông", "THCS": "trung học cơ sở",
    "ĐHQG": "Đại học Quốc gia", "GDĐT": "giáo dục đào tạo", "BHXH": "bảo hiểm xã hội", "BHYT": "bảo hiểm y tế",
    "CLB": "câu lạc bộ", "HLV": "huấn luyện viên", "NXB": "nhà xuất bản", "TTXVN": "Thông tấn xã Việt Nam",
    "ĐBQH": "đại biểu Quốc hội", "TNGT": "tai nạn giao thông", "VNĐ": "đồng", "VND": "đồng",
}
TITLES = {"PGS.TS": "phó giáo sư tiến sĩ", "GS.TS": "giáo sư tiến sĩ", "ThS": "thạc sĩ", "PGS": "phó giáo sư",
          "GS": "giáo sư", "TS": "tiến sĩ", "BS": "bác sĩ", "TP": "thành phố", "Q": "quận", "P": "phường"}
UNITS = {
    "km/h": "ki lô mét trên giờ", "m/s": "mét trên giây", "km2": "ki lô mét vuông", "km²": "ki lô mét vuông",
    "m2": "mét vuông", "m²": "mét vuông", "m3": "mét khối", "m³": "mét khối", "km": "ki lô mét", "cm": "xen ti mét",
    "mm": "mi li mét", "kg": "ki lô gam", "mg": "mi li gam", "ml": "mi li lít", "ha": "héc ta", "m": "mét",
    "độ C": "độ xê", "độ F": "độ ép", "độ": "độ", "g": "gam", "l": "lít", "°C": "độ xê", "°F": "độ ép", "%": "phần trăm", "đ": "đồng", "₫": "đồng",
    "VNĐ": "đồng", "VND": "đồng", "USD": "đô la Mỹ",
}
UNIT_PATTERN = "|".join(re.escape(unit) for unit in sorted(UNITS, key=len, reverse=True))
NUMBER_PATTERN = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?"
TEMPERATURE_UNITS = {"độ C", "độ F", "°C", "°F", "độ"}
ROMAN_PATTERN = r"(?:[IVXLC]{2,}|[IVX])"
COUNTED_NOUNS = r" (?:trận|lần|năm|ngày|tháng|tuần|người|điểm|bàn|giờ|ván|hiệp|triệu|tỷ|nghìn|viên|phút|giây|đồng|cái|con|bát|ly|cốc|tiếng|bữa)\b"
AFTER_SCORE = r"\s*(?:$|[.,;:!?)\]\"”…\n]|(?:trước|trong|sau|ở|và|để|khi|tại|ngay|nhưng|vào|trên|nhờ|chung cuộc|đầy)\b)"
PLACE_LEADS = {"ở", "tại", "thuộc", "về", "đến", "từ", "dân", "an", "qua"}
ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def read_group(number: int, full: bool) -> str:
    hundreds, tens, ones = number // 100, number // 10 % 10, number % 10
    words = []
    if hundreds or full:
        words += [DIGITS[hundreds], "trăm"]
    if tens == 0:
        if ones:
            words += (["linh"] if words else []) + [DIGITS[ones]]
    else:
        words += ["mười"] if tens == 1 else [DIGITS[tens], "mươi"]
        if ones == 1 and tens > 1:
            words.append("mốt")
        elif ones == 5:
            words.append("lăm")
        elif ones:
            words.append(DIGITS[ones])
    return " ".join(words)


def read_integer(number: int) -> str:
    if number == 0:
        return DIGITS[0]
    if number >= 10**12:
        return read_digits(str(number))
    groups = []
    while number:
        groups.append(number % 1000)
        number //= 1000
    highest = len(groups) - 1
    return " ".join(read_group(groups[index], index != highest) + SCALES[index]
                    for index in range(highest, -1, -1) if groups[index])


def read_digits(digits: str) -> str:
    return " ".join(DIGITS[int(digit)] for digit in digits if digit.isdecimal())


def read_whole(digits: str) -> str:
    return read_digits(digits) if len(digits) > 12 or len(digits) > 1 and digits[0] == "0" else read_integer(int(digits))


def read_number(token: str) -> str:
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", token):
        token = token.replace(".", "")
    separator = next((mark for mark in ",." if mark in token), None)
    if separator is None:
        return read_whole(token)
    whole, fraction = token.split(separator)
    fraction_words = read_digits(fraction) if fraction[0] == "0" or len(fraction) > 2 else read_integer(int(fraction))
    return f"{read_whole(whole)} {'phẩy' if separator == ',' else 'chấm'} {fraction_words}"


def read_roman(token: str) -> int | None:
    if not re.fullmatch(r"(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})", token) or not token:
        return None
    values = [ROMAN_VALUES[letter] for letter in token]
    return sum(-value if any(value < later for later in values[index + 1:index + 2]) else value
               for index, value in enumerate(values))


def normalize_segment(text: str, warnings: list[str]) -> str:
    def warn(token, reason):
        warnings.append(f"{token}: {reason}")

    def full_date(match):
        day, month, year = int(match["day"]), int(match["month"]), int(match["year"])
        if not 1 <= day <= 31 or not 1 <= month <= 12:
            return match[0]
        prefix = match["prefix"] or "ngày "
        return f"{prefix}{'mùng ' if day <= 10 else ''}{read_integer(day)} tháng {read_month(month)} năm {read_integer(year)}"

    def read_month(month):
        return "tư" if month == 4 else read_integer(month)

    def short_date(match):
        day, month = int(match["day"]), int(match["month"])
        if not 1 <= day <= 31 or not 1 <= month <= 12:
            return match[0]
        if match["mark"] == "-":
            warn(match[0], "có thể là ngày tháng hoặc khoảng ngày, đang đọc là ngày tháng")
        return f"{match['prefix']}{'mùng ' if day <= 10 else ''}{read_integer(day)} tháng {read_month(month)}"

    def padded_date_part(match):
        number = int(match["number"])
        if match["prefix"].lower() == "tháng ":
            return match["prefix"] + read_month(number)
        return f"{match['prefix']}mùng {read_integer(number)}"

    def thousands(match):
        warn(match[0], "đang đọc dấu phẩy là dấu phân cách hàng nghìn")
        return match[0].replace(",", ".")

    def ratio(match):
        return f"{match['prefix']}{read_number(match['first'])} trên {read_number(match['second'])}"

    def is_score(match):
        if max(len(match["first"]), len(match["second"])) > 2:
            return False
        if match["score"] and match["score"].lower() in ("tỷ số ", "tỉ số "):
            return True
        if not re.match(AFTER_SCORE, match.string[match.end():]):
            return False
        if match["score"]:
            return True
        sentence = re.split(r"[.!?;,\n]", match.string[max(0, match.start() - 60):match.start()])[-1]
        return bool(re.search(r"\b(?:(?<!chiến )thắng|thua(?! lỗ)|(?<!điều )(?<!cộng )(?:hòa|hoà)(?! bình)|tỷ số|tỉ số)\b", sentence, re.IGNORECASE))

    def month_year(match):
        month = int(match["month"])
        if not 1 <= month <= 12:
            return match[0]
        return f"{match['prefix']}{read_month(month)} năm {read_integer(int(match['year']))}"

    def clock(match):
        hour, minute = int(match["hour"]), int(match["minute"] or 0)
        if hour > 24 or minute > 59:
            return match[0]
        return f"{read_integer(hour)} giờ" + (f" {read_integer(minute)}" if minute else "")

    def fraction(match):
        warn(match[0], "có thể là ngày hoặc phân số, đang đọc là phân số")
        return f"{read_integer(int(match[1]))} phần {read_integer(int(match[2]))}"

    def number_range(match):
        first, second = match["first"], match["second"]
        if is_score(match):
            return f"{match['score'] or ''}{read_number(first)} {read_number(second)}"
        if float(first.replace(".", "").replace(",", ".")) < float(second.replace(".", "").replace(",", ".")):
            return f"{match['score'] or ''}{first} đến {second}"
        warn(match[0], "không rõ là khoảng số, tỷ số hay mã")
        return f"{match['score'] or ''}{first} {second}"

    def roman(match):
        def read_token(token):
            value = read_roman(token[0])
            return read_integer(value) if value else token[0]

        numerals = re.sub(r" ?[-–] ?", " đến ", match["numerals"])
        return match["prefix"] + re.sub(ROMAN_PATTERN, read_token, numerals)

    def unit(match):
        sign = "âm " if match["sign"] else ""
        if sign and starts_line(match) and match["unit"] not in TEMPERATURE_UNITS:
            sign = "- "
        return f"{sign}{read_number(match['number'])} {UNITS[match['unit']]}"

    def starts_line(match):
        return not match.string[:match.start()].rpartition("\n")[2].strip()

    def negative(match):
        return match[0] if starts_line(match) else f"âm {read_number(match['number'])}"

    def title(match):
        following = match.string[match.end():match.end() + 1]
        if following.isalpha() and not following.isupper():
            return match[0]
        if match["title"] in ("Q", "P") and following.isalpha():
            words = match.string[:match.start()].split()
            warn(match[0].strip(), "có thể là quận, phường hoặc tên viết tắt")
            if words and words[-1].lower() not in PLACE_LEADS and not words[-1].endswith(","):
                return match[0]
        return TITLES[match["title"]] + " "

    replacements = (
        (r"(?<![\w.,])1[89]00(?:[ .]\d{4}(?:\d{2})?|[ .]\d{3}[ .]\d{3}|[ .]\d{2}[ .]\d{2}(?:[ .]\d{2})?)(?![\d.,]*\d)", lambda match: read_digits(match[0])),
        (r"(?<![\d.,])\d{1,3}(?:,\d{3}){2,}(?!\d|,\d)", thousands),
        (r"(?P<prefix>\b(?i:tỷ số|tỉ số) )(\d{1,2}):(\d{1,2})(?![\d:])", lambda match: f"{match['prefix']}{read_number(match[2])} {read_number(match[3])}"),
        (rf"(?P<prefix>\b(?i:tỷ lệ|tỉ lệ|pha loãng|pha) )(?P<first>{NUMBER_PATTERN}) ?[:/] ?(?P<second>{NUMBER_PATTERN})(?!\d)", ratio),
        (r"(?<![\w.])(?:\+84[ .-]?\d{2}|0\d{2})(?:[ .-]?\d){6,8}(?![\d.,]*\d)", lambda match: read_digits(match[0].replace("+84", "0"))),
        (r"(?P<prefix>\b[Nn]gày )?(?<![\d/-])(?P<day>\d{1,2})(?P<mark>[/-])(?P<month>\d{1,2})(?P=mark)(?P<year>\d{4})(?![\d/-])", full_date),
        (r"(?P<prefix>\b[Tt]háng )(?P<month>\d{1,2})[/-](?P<year>\d{4})(?![\d/-])", month_year),
        (r"(?P<prefix>\b(?:[Nn]gày|[Ss]áng|[Tt]rưa|[Cc]hiều|[Tt]ối|[Đđ]êm|[Hh]ôm) )(?P<day>\d{1,2})(?P<mark>/)(?P<month>\d{1,2})(?![\d/])", short_date),
        (rf"(?P<prefix>\b(?i:ngày|hôm|sáng|trưa|chiều|tối|đêm) )(?P<day>\d{{1,2}})(?P<mark>-)(?P<month>\d{{1,2}})(?![\d/-]|h\b|{COUNTED_NOUNS}| ?(?:{UNIT_PATTERN})(?![\w/²³]))", short_date),
        (r"(?P<prefix>\b(?:[Nn]gày|[Tt]háng) )(?P<number>0[1-9])(?![\d/.,-]*\d)", padded_date_part),
        (r"(?<![\w:.,-])(\d{1,2}(?:h\d{0,2}|:\d{2})?) ?[-–] ?(?=\d{1,2}(?:h|:\d{2}))", lambda match: match[1] + " đến "),
        (r"(?<![\d:.,])(?P<hour>\d{1,2})(?:[hH:](?P<minute>\d{2})|h(?P<empty>))(?![\w:])", clock),
        (r"(?<![\d/.,])(\d{1,2})/(\d{1,2})(?![\d/])", fraction),
        (rf"(?P<score>\b(?i:tỷ số|tỉ số|(?<!chiến )thắng|thua|(?<!điều )hòa|(?<!điều )hoà) )?(?<![\w.,-])(?P<first>{NUMBER_PATTERN}) ?[-–] ?(?P<second>{NUMBER_PATTERN})(?![\d-])", number_range),
        (rf"(?P<prefix>\b(?i:thế kỷ|thế kỉ|chương|phần|khóa|khoá|quý|tập|hồi|lần thứ|đại hội) )(?P<numerals>{ROMAN_PATTERN}(?:(?:, | và | đến | ?[-–] ?){ROMAN_PATTERN})*)\b", roman),
        (r"(?P<prefix>\b(?:[Pp]hòng|[Mm]ã số|[Mm]ã|[Bb]iển số) )(?P<code>\d{4,})\b", lambda match: match["prefix"] + read_digits(match["code"])),
        (rf"(?P<sign>(?<![\w-])-)?(?<![\d.,])(?P<number>{NUMBER_PATTERN}) ?(?P<unit>{UNIT_PATTERN})(?![\w/²³])", unit),
        (r"(?<![\d.,])\d+(?:,\d+){2,}(?!\d|[.,]\d)", lambda match: ", ".join(read_number(part) for part in match[0].split(","))),
        (rf"(?<= )-(?P<number>{NUMBER_PATTERN})(?![\w]|[.,]\d)", negative),
        (rf"(?<![\w.,])(?:{NUMBER_PATTERN})(?![\w]|[.,]\d)", lambda match: read_number(match[0])),
    )
    abbreviation_pattern = "|".join(re.escape(key) for key in sorted(ABBREVIATIONS, key=len, reverse=True))
    text = re.sub(rf"(?<![\w.])(?:{abbreviation_pattern})(?!\w)", lambda match: ABBREVIATIONS[match[0]], text)
    title_pattern = "|".join(re.escape(key) for key in sorted(TITLES, key=len, reverse=True))
    text = re.sub(rf"(?<![\w.])(?P<title>{title_pattern})(?:\. ?| )(?=[^\W_])", title, text)
    for match in re.finditer(r"(?<![\d.,])[1-9]\d{0,2},\d00(?![\d,])", text):
        warn(match[0], "dấu phẩy có thể là phân cách hàng nghìn, đang đọc là số thập phân")
    for pattern, replacement in replacements:
        text = re.sub(pattern, replacement, text)
    for match in re.finditer(r"\w*\d\w*|\b[BCDĐFGHJKLMNPQRSTVWXZ]{2,}\b", text):
        warn(match[0], "chưa có luật đọc, hãy thêm vào từ điển phát âm")
    return text


def apply_reading_rules(text: str) -> tuple[str, list[str]]:
    warnings: list[str] = []
    parts = re.split(r"(\[pause=[^\]]*(?:\]|$))", unicodedata.normalize("NFC", text))
    spoken = "".join(part if part.startswith("[pause=") else normalize_segment(part, warnings) for part in parts)
    return spoken, list(dict.fromkeys(warnings))
