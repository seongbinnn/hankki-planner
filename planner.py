import json
from math import ceil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DAYS = ("월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일")
NUTRIENTS = {"kcal": "열량", "carbs": "탄수화물", "protein": "단백질", "fat": "지방"}


def load_catalog():
    catalog = json.loads((ROOT / "data/recipes.json").read_text(encoding="utf-8"))
    recipes = {recipe["id"]: recipe for recipe in catalog["recipes"]}
    prices = pd.read_csv(ROOT / "data/prices.csv").set_index("재료").to_dict("index")
    if not recipes:
        raise ValueError("레시피 데이터가 비어 있어요.")
    for recipe in recipes.values():
        for item in recipe["ingredients"]:
            package = prices.get(item["name"])
            if not package or package["단위"] != item["unit"] or package["포장량"] <= 0:
                raise ValueError(f"{item['name']}의 단가와 단위를 확인해 주세요.")
    return recipes, prices, catalog["date"]


def ingredient_names(recipe):
    return [item["name"] for item in recipe["ingredients"]]


def plan_week(meals, recipes, prices, pantry):
    amounts = {}
    packs = {}
    daily_cost = dict.fromkeys(DAYS, 0)
    nutrition = dict.fromkeys(NUTRIENTS, 0)
    minutes = 0

    for day in DAYS:
        if day not in meals:
            continue
        recipe_id, servings = meals[day]
        recipe = recipes[recipe_id]
        minutes += recipe["minutes"]
        for key in NUTRIENTS:
            nutrition[key] += recipe["nutrition"][key] * servings
        for item in recipe["ingredients"]:
            name = item["name"]
            package = prices[name]
            if name in pantry or package["가격"] == 0:
                continue
            amount = round(amounts.get(name, 0) + float(item["quantity"]) * servings, 6)
            total_packs = ceil(amount / package["포장량"])
            extra_packs = total_packs - packs.get(name, 0)
            daily_cost[day] += extra_packs * package["가격"]
            amounts[name] = amount
            packs[name] = total_packs

    purchases = []
    for name in sorted(amounts):
        package = prices[name]
        purchases.append({
            "재료": name, "필요량": amounts[name], "단위": package["단위"],
            "포장당 수량": package["포장량"], "포장 단위": package["포장"],
            "구매 포장 수": packs[name], "포장당 가격(원)": package["가격"],
            "예상 비용(원)": packs[name] * package["가격"],
        })
    return {"daily_cost": daily_cost, "purchases": purchases, "nutrition": nutrition,
            "minutes": minutes, "cost": sum(daily_cost.values())}


def recommend(recipes, prices, conditions):
    results = []
    excluded = set(conditions["exclude"])
    for recipe_id, recipe in recipes.items():
        if recipe["minutes"] > conditions["minutes"] or excluded.intersection(ingredient_names(recipe)):
            continue
        max_tools = conditions["max_tools"]
        if max_tools is not None and len(recipe["tools"]) > max_tools:
            continue
        week = plan_week({DAYS[0]: (recipe_id, conditions["servings"])}, recipes, prices, conditions["pantry"])
        if week["cost"] <= conditions["budget"]:
            results.append({"recipe": recipe, "cost": week["cost"], "missing": week["purchases"]})
    results.sort(key=lambda row: (
        len(row["recipe"]["tools"]), len(row["missing"]), row["cost"], row["recipe"]["minutes"], row["recipe"]["name"],
    ))
    return results
