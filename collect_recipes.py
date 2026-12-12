import json
import re
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
SOURCE_URL = "https://www.foodsafetykorea.go.kr/api/newDatasetDetail.do?svc_no=COOKRCP01"
BOOK_URL = "https://www.foodsafetykorea.go.kr/upload/20170417/20170417053825_1492418305214.pdf"
NUTRITION_KEYS = ("kcal", "carbs", "protein", "fat")
AMOUNT = re.compile(r"(.+?)\s*(\d+(?:[.]\d+)?)\s*(g|ml|㎖|장)$", re.I)
NAMES = {
    "다진 쇠고기": "쇠고기",
    "다진 양파": "양파",
    "다진마늘": "마늘",
    "다진 마늘": "마늘",
    "다진 호박": "애호박",
    "다진 당근": "당근",
    "다진 표고버섯": "표고버섯",
    "다진 호두": "호두",
    "다진 대파": "대파",
    "다진 땅콩": "땅콩",
    "다진 오이피클": "오이피클",
    "흰 후추": "후추",
    "통깨": "참깨",
    "매실즙": "매실액",
    "조선부추": "부추",
    "칵테일새우": "새우",
    "멸치": "국물용 멸치",
    "파": "대파",
    "황태": "황태채",
    "빨강 파프리카": "파프리카",
    "노랑 파프리카": "파프리카",
    "청피망": "피망",
    "호박": "애호박",
}
SMALL_AMOUNTS_G = {"소금": 0.5, "참깨": 1, "후추": 0.25, "간장": 3, "올리브유": 4}
HEADINGS = {
    "취나물밥", "청국장쌈장", "채소준비", "누룽지 죽", "고구마죽", "새우두부계란찜", "고명",
    "부추 콩가루 찜", "양념장", "방울토마토 소박이", "오이무침", "순두부사과 소스", "북엇국",
    "멸치육수", "두부완자", "황태해장국", "된장국", "구운 가지 닭가슴살 샐러드", "들깨 드레싱",
    "버섯구이", "곁들임", "두부타르타르 소스", "구운채소", "간장 레몬 소스", "치커리 샐러드",
    "올리브마늘 드레싱",
}


def read_public_table(html):
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", class_="dataset")
    if table is None:
        raise ValueError("공개 레시피 표를 찾을 수 없어요.")
    public_rows = {}
    for row in table.find_all("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td")]
        if len(cells) > 14 and cells[0].isdecimal():
            public_rows[cells[0]] = cells
    if not public_rows:
        raise ValueError("공개 레시피 표를 읽지 못했습니다. 출처의 표 구조를 확인하세요.")
    return public_rows


def parse_ingredients(text):
    amounts = {}
    estimates = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line in HEADINGS:
            continue
        line = re.sub(r"\([^()]*\)|\([^)]*$", "", line)
        for part in line.split(","):
            part = part.strip()
            if not part or part == "표고버섯 기둥":
                continue
            match = AMOUNT.fullmatch(part)
            if match:
                raw_name, amount, unit = match.groups()
                name = NAMES.get(raw_name.strip(), raw_name.strip())
                unit = unit.lower().replace("㎖", "ml")
            elif part.endswith("약간"):
                raw_name = part.removesuffix("약간").strip()
                name = NAMES.get(raw_name, raw_name)
                amount, unit = SMALL_AMOUNTS_G[name], "g"
                estimates.add((name, unit))
            else:
                raise ValueError(f"단위를 확인할 재료: {part}")
            key = (name, unit)
            amounts[key] = amounts.get(key, 0) + float(amount)
    return [
        {"name": name, "quantity": f"{amount:g}", "unit": unit, "estimated": (name, unit) in estimates}
        for (name, unit), amount in amounts.items()
    ]


def collect(html, notes, date):
    public_rows = read_public_table(html)
    recipes = []
    for recipe_id in sorted(notes, key=int):
        local = notes[recipe_id]
        cells = public_rows[recipe_id]
        page = local["page"]
        nutrition = dict(zip(NUTRITION_KEYS, map(float, cells[5:9])))
        differences = {}
        if recipe_id == "31" and nutrition["carbs"] != 7:
            differences["carbs"] = {"preview": nutrition["carbs"], "book": 7.0}
            nutrition["carbs"] = 7.0
        recipes.append({
            "id": recipe_id, "name": cells[1], "method": cells[2], "category": local["category"],
            "minutes": local["minutes"], "tools": local["tools"], "note": local.get("note", ""),
            "ingredients": parse_ingredients(cells[13]), "nutrition": nutrition, "steps": local["steps"],
            "source_url": SOURCE_URL, "book_url": f"{BOOK_URL}#page={page}",
            "nutrition_differences": differences,
        })
    return {"source_url": SOURCE_URL, "provider": "식품의약품안전처", "source_rows": len(public_rows),
            "date": date, "recipes": recipes}


def main():
    with urlopen(SOURCE_URL, timeout=60) as response:
        html = response.read()
    notes = json.loads((ROOT / "data" / "menu_notes.json").read_text(encoding="utf-8"))
    date = datetime.now(ZoneInfo("Asia/Seoul")).date().isoformat()
    data = collect(html, notes, date)
    output = ROOT / "data" / "recipes.json"
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
