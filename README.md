# 한끼만들기

냉장고 재료와 한 끼 예산으로 메뉴를 찾고, 설거지가 적은 순으로 비교하는 자취 요리 플래너입니다. 추천에서 고른 메뉴를 주간 식단에 담으면 요일별 결제 예상액, 영양 합계, 장보기 CSV가 이어집니다.

## 내 컴퓨터에서 열기

ZIP을 풀고 `app.py`가 있는 폴더에서 실행합니다. Python 3.12를 기준으로 배포합니다.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

처음에는 `예시로 시작`을 누르면 준비된 재료와 추천 결과를 볼 수 있습니다. 첫 추천인 순두부 사과 소스 오이무침을 월·화요일에 각각 1인분씩 담으면 월요일 4,600원, 화요일 0원으로 표시됩니다. 장보기에는 순두부 80g과 땅콩 20g이 모이고, 필요한 포장은 각각 한 개입니다.

## Streamlit Community Cloud에 배포하기

1. ZIP을 풀고 내용물을 그대로 GitHub 저장소에 올립니다. `app.py`, `data/`, 숨김 폴더 `.streamlit/`이 저장소에서 보이는지 확인합니다.
2. [Streamlit Community Cloud](https://share.streamlit.io/)에서 `Create app`을 누르고 저장소와 브랜치를 고릅니다. `Main file path`에는 `app.py`를 입력합니다.
3. 기본 Python 버전이 3.12인지 확인하고 `Deploy`를 누릅니다. 데이터는 앱에 포함되어 있어 Secrets를 설정할 필요가 없습니다.
4. 배포된 URL에서 예시 추천, 식단 등록, 장보기 다운로드를 한 번씩 열어봅니다. 기말 보고서의 `3. 웹배포 링크 주소`와 eTL 과제 댓글에 같은 URL을 입력합니다. 교수님이 로그인 없이 열어야 한다면 시크릿 창에서 URL을 확인합니다.

자세한 화면은 [Streamlit 공식 배포 가이드](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)를 참고하세요.

## 데이터와 계산

- 2026년 12월 11일 식품의약품안전처 [조리식품의 레시피 DB 공개 표](https://www.foodsafetykorea.go.kr/api/newDatasetDetail.do?svc_no=COOKRCP01)의 미리보기 30건 중 16건을 수집했습니다. [공공데이터포털 이용 안내](https://www.data.go.kr/data/15060073/openapi.do)와 [공식 요리책](https://www.foodsafetykorea.go.kr/upload/20170417/20170417053825_1492418305214.pdf)에서 출처와 1인분 기준을 확인했습니다.
- 원문의 재료와 분량을 정리하고 1인분 영양을 요리책과 대조했습니다. 방울토마토 소박이의 탄수화물은 표 9g, 요리책 7g으로 달라 요리책 값을 사용했습니다. 앱의 조리 순서는 원문을 요약했습니다.
- 물과 쌀뜨물은 집에서 준비하는 것으로 가정합니다. 선택한 보유 재료는 충분한 것으로 봅니다. 포장 용량·가격 및 조리 시간은 비교용 추정치입니다. 도구는 레시피 조리 과정에 쓰이는 종류를 한 번씩 셉니다.
- 주간 식단에는 요일마다 한 메뉴를 담을 수 있습니다. 새로고침하면 식단이 초기화될 수 있으므로 필요한 목록은 CSV로 저장하세요.

## 수업에서 적용한 내용

| 수업자료 | 앱에서 사용한 코드 |
| --- | --- |
| 9장 | `streamlit run app.py`로 실행하고 GitHub와 Streamlit Community Cloud에서 배포 |
| 10장 | 선택창과 버튼으로 조건 입력, `st.tabs`로 화면 구분, `st.bar_chart`로 비용 표시, `st.download_button`으로 CSV 저장 |
| 11장 | `pd.read_csv`로 재료 가격을 읽고 `DataFrame`으로 식단과 장보기 목록 정리 |
| 12장 | `urlopen`으로 공개 페이지의 HTML을 읽고 `BeautifulSoup`의 `find`와 `find_all`로 표에서 데이터 수집 |

요일별 메뉴를 탭 사이에서 이어서 쓰기 위해 `st.session_state`를 추가했습니다. 포장 수는 누적 필요량을 포장량으로 나눈 뒤 `ceil`로 올림해 계산합니다.

### 데이터 수집 재현

`collect_recipes.py`는 공개 HTML 표를 읽어 `data/recipes.json`을 만듭니다. 배포용 파일에는 수집한 레시피가 포함되어 있습니다. 데이터 갱신이 필요한 경우 아래처럼 실행하세요.

```sh
python -m pip install beautifulsoup4
python collect_recipes.py
```

요리책과 대조해 확인한 방울토마토 소박이의 탄수화물 7g은 수집 코드에 기록했습니다. 메뉴 선별, 도구, 단계 요약은 `data/menu_notes.json`에 있고 포장 가격은 `data/prices.csv`에 있습니다.
