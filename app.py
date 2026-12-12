import pandas as pd
import streamlit as st

from planner import DAYS, NUTRIENTS, ingredient_names, load_catalog, plan_week, recommend

DEFAULTS = {"pantry": [], "servings": 1, "budget": 10000, "minutes": 30, "max_tools": None, "exclude": []}
EXAMPLE_PANTRY = ["오이", "사과", "양파", "달걀", "당근", "참기름", "소금", "참깨", "후추"]


def start_example():
    st.session_state.update(DEFAULTS)
    st.session_state["pantry"] = EXAMPLE_PANTRY


def show_search(ingredients):
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)

    with st.form("menu_search"):
        st.subheader("냉장고에서 시작하기")
        pantry = st.multiselect("냉장고 재료 선택", ingredients, key="pantry", placeholder="예: 달걀, 두부, 양파")
        people, budget_input, time_input = st.columns(3)
        servings = people.number_input("인분", 1, 6, key="servings")
        budget = budget_input.number_input("장보기 예산 (원)", 0, 150000, step=1000, key="budget")
        minutes = time_input.number_input("조리 시간 (분)", 5, 120, step=5, key="minutes")
        with st.expander("추가 조건"):
            max_tools = st.selectbox("씻을 조리도구 개수", [None, 2, 3, 4, 5, 6], key="max_tools",
                                     format_func=lambda value: "제한 없음" if value is None else f"{value}개 이하")
            exclude = st.multiselect("빼고 싶은 재료", ingredients, key="exclude", placeholder="선택 사항")
        find, example = st.columns(2)
        submitted = find.form_submit_button("메뉴 찾기", type="primary", width="stretch")
        tried_example = example.form_submit_button("예시로 시작", on_click=start_example, width="stretch")
    if submitted or tried_example:
        st.session_state["conditions"] = {
            "pantry": pantry, "servings": servings, "budget": budget, "minutes": minutes,
            "max_tools": max_tools, "exclude": exclude,
        }
    return st.session_state.get("conditions")


def nutrition_text(nutrition, servings=1):
    parts = []
    for key, label in NUTRIENTS.items():
        unit = "kcal" if key == "kcal" else "g"
        parts.append(f"{label} {nutrition[key] * servings:g}{unit}")
    return " · ".join(parts)


def show_recipe(recipe, servings, purchases, prices):
    st.write(f"**{servings}인분 영양**　{nutrition_text(recipe['nutrition'], servings)}")
    if recipe["note"]:
        st.caption(recipe["note"])
    to_buy = {item["재료"]: item for item in purchases}
    rows = []
    for item in recipe["ingredients"]:
        name = item["name"]
        quantity = float(item["quantity"]) * servings
        amount = f"{quantity:g}{item['unit']}"
        if item["estimated"]:
            amount = f"약 {amount}"
        shopping = "보유" if prices[name]["가격"] else "집에서 준비"
        if name in to_buy:
            package = to_buy[name]
            shopping = f"{package['구매 포장 수']}{package['포장 단위']} · {package['예상 비용(원)']:,}원"
        rows.append({"재료": name, "필요량": amount, "장보기": shopping})
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.markdown("**만드는 순서**")
    for number, step in enumerate(recipe["steps"], 1):
        st.markdown(f"{number}. {step}")
    st.caption(f"[식품안전나라 공개 레시피 표]({recipe['source_url']}) · [공식 요리책 해당 쪽]({recipe['book_url']})")


def show_results(recipes, prices, conditions, meals):
    results = recommend(recipes, prices, conditions)
    servings = conditions["servings"]
    st.subheader(f"추천 메뉴 {len(results)}개")
    st.caption(f"{servings}인분 · {conditions['budget']:,}원 이하 · {conditions['minutes']}분 이내 · 설거지 도구가 적은 순")
    if not results:
        st.info("재료를 더 선택하거나 예산·시간·추가 조건을 조정한 뒤 메뉴 찾기를 눌러 보세요.")
        return

    if len(results) > 5 and not st.checkbox("추천 메뉴 모두 보기"):
        results = results[:5]
    for result in results:
        recipe = result["recipe"]
        recipe_id = recipe["id"]
        purchases = result["missing"]
        missing = ", ".join(item["재료"] for item in purchases)
        tools = ", ".join(recipe["tools"])
        with st.container(border=True):
            st.markdown(f"### {recipe['name']}")
            st.write(f"**{result['cost']:,}원** · 약 {recipe['minutes']}분 · 씻을 도구 {len(recipe['tools'])}개")
            st.caption(f"도구 | {tools}")
            st.write(f"**추가로 살 재료**　{missing or '없음'}")
            with st.expander("식단에 담기"):
                day = st.selectbox("요일 선택", DAYS, key=f"add_day_{recipe_id}")
                if day in meals:
                    st.caption(f"기존 메뉴 {recipes[meals[day][0]]['name']}을(를) 바꿉니다.")
                if st.button("이 요일에 담기", key=f"add_{recipe_id}", type="primary"):
                    meals[day] = (recipe_id, servings)
                    st.success(f"{day}에 {servings}인분을 담았어요. 주간 식단 탭에서 확인하세요.")
            with st.expander("레시피 자세히"):
                show_recipe(recipe, servings, purchases, prices)


def edit_week(meals, recipes, excluded):
    with st.expander("요일 메뉴 고르기 · 수정", expanded=not meals):
        day = st.selectbox("편집할 요일", DAYS)
        saved_id, saved_servings = meals.get(day, (None, 1))
        choices = [recipe_id for recipe_id, recipe in recipes.items()
                   if recipe_id == saved_id or not excluded.intersection(ingredient_names(recipe))]
        editor_key = f"edit_{day}_{saved_id}_{saved_servings}"
        with st.form(editor_key, border=False):
            recipe_id = st.selectbox("메뉴", choices, index=choices.index(saved_id) if saved_id else None,
                                     format_func=lambda key: recipes[key]["name"], placeholder="메뉴를 고르세요")
            servings = st.number_input("식단 인분", 1, 6, value=saved_servings)
            save, clear = st.columns(2)
            saved = save.form_submit_button("식단 저장", type="primary", width="stretch")
            cleared = clear.form_submit_button("요일 비우기", disabled=saved_id is None, width="stretch")
        if saved and recipe_id:
            meals[day] = (recipe_id, servings)
            st.rerun()
        if cleared:
            meals.pop(day, None)
            st.rerun()
        if saved:
            st.info("식단에 담을 메뉴를 고르세요.")


def show_week(meals, recipes, prices, conditions):
    st.subheader("주간 식단")
    excluded = set(conditions["exclude"])
    edit_week(meals, recipes, excluded)
    week = plan_week(meals, recipes, prices, conditions["pantry"])
    if not meals:
        st.info("위에서 메뉴를 고르거나 오늘 메뉴 탭의 추천 결과에서 식단에 담아 보세요.")
        return week

    for day, (recipe_id, _) in meals.items():
        if excluded.intersection(ingredient_names(recipes[recipe_id])):
            st.warning(f"{day} 메뉴에 빼기로 선택한 재료가 들어 있어요. 요일 메뉴를 확인하세요.")
    cost, time = st.columns(2)
    cost.metric("예상 장보기 합계", f"{week['cost']:,}원")
    time.metric("총 조리 시간", f"약 {week['minutes']}분")
    st.write(f"**영양 합계**　{nutrition_text(week['nutrition'])}")
    rows = []
    for day in DAYS:
        recipe_id, servings = meals.get(day, (None, 0))
        name = recipes[recipe_id]["name"] if recipe_id else "비어 있음"
        rows.append({"요일": day, "메뉴": name, "인분": str(servings) if servings else "—",
                     "예상 비용": f"{week['daily_cost'][day]:,}원"})
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.markdown("#### 요일별 장보기 비용")
    chart = pd.DataFrame({"요일": [day[0] for day in DAYS], "예상 비용(원)": list(week["daily_cost"].values())})
    st.bar_chart(chart, x="요일", y="예상 비용(원)", sort=False, height=230)
    st.caption("구매 비용은 포장이 처음 필요한 날에 잡혀요. 남은 양은 다음 끼니에 사용해요.")
    return week


def show_shopping(meals, week):
    st.subheader("장보기 목록")
    if not meals:
        st.info("주간 식단 탭에서 메뉴를 담으면 여기에 필요한 재료가 모여요.")
        return
    if not week["purchases"]:
        st.success("보유 재료로 만들 수 있어요. 추가 장보기 비용은 0원이에요.")
        return

    shopping = pd.DataFrame(week["purchases"])
    st.metric("예상 결제액", f"{week['cost']:,}원")
    display = pd.DataFrame({
        "재료": shopping["재료"],
        "필요량": [f"{amount:g}{unit}" for amount, unit in zip(shopping["필요량"], shopping["단위"])],
        "살 포장": shopping["구매 포장 수"].astype(str) + shopping["포장 단위"],
        "예상 비용": shopping["예상 비용(원)"].map(lambda cost: f"{cost:,}원"),
    })
    st.dataframe(display, hide_index=True)
    csv = shopping.to_csv(index=False).encode("utf-8-sig")
    st.download_button("장보기 CSV 받기", csv, "한끼만들기_장보기.csv", "text/csv", type="primary")
    st.caption("포장 용량과 가격은 비교용 추정치예요.")


def main():
    st.set_page_config(page_title="한끼만들기 · 자취 요리 플래너")
    st.title("한끼만들기")
    st.caption("냉장고 재료로 만들 메뉴를 찾고 장보기까지 준비하는 자취 요리 플래너")
    try:
        recipes, prices, date = load_catalog()
    except (OSError, ValueError, KeyError):
        st.error("레시피와 가격을 열 수 없어요. 배포 폴더의 data/recipes.json과 data/prices.csv를 확인해 주세요.")
        return

    meals = st.session_state.setdefault("meals", {})
    today, week_tab, shopping_tab = st.tabs(["오늘 메뉴", "주간 식단", "장보기"])
    with today:
        ingredients = sorted(name for name in prices if prices[name]["가격"] > 0)
        conditions = show_search(ingredients)
        if conditions:
            show_results(recipes, prices, conditions, meals)
    with week_tab:
        week = show_week(meals, recipes, prices, conditions or DEFAULTS)
    with shopping_tab:
        show_shopping(meals, week)

    with st.expander("사용 방법과 데이터 출처"):
        st.markdown("""1. 냉장고에 있는 재료를 고르고 **메뉴 찾기**를 누르세요.
2. 메뉴를 비교해 **식단에 담기**에서 요일을 고르세요.
3. **주간 식단**에서 비용과 영양을 보고 **장보기**에서 목록을 받으세요.""")
        st.caption("보유로 선택한 재료는 충분하다고 가정해요. 조리 시간과 포장 가격은 추정치예요.")
        st.caption(f"공개 레시피 {len(recipes)}개 · 수집일 {date}")
        st.markdown("[식품안전나라 조리식품 레시피 DB](https://www.foodsafetykorea.go.kr/api/newDatasetDetail.do?svc_no=COOKRCP01)")


if __name__ == "__main__":
    main()
