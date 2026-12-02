import json
import os
import random
import urllib.request
from datetime import datetime
import streamlit as st

# 1. 페이지 기본 설정 (모바일 화면 최적화)
st.set_page_config(
    page_title="LOTTO 6/45 STUDIO",
    page_icon="🎱",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# 2. 커스텀 CSS (연한 하늘색 배경 + 굵은 검은색 글씨 + 모바일 카드 디자인)
st.markdown(
    """
    <style>
    /* 전체 배경 및 기본 글자 스타일 */
    .stApp {
        background-color: #E0F2FE;
        color: #000000;
        font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif;
    }
    
    /* 상단 불필요한 여백 및 Streamlit 기본 헤더 숨김 */
    header[data-testid="stHeader"] {
        background-color: rgba(0,0,0,0);
    }
    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 2rem !important;
        max-width: 440px !important;
    }

    /* 모든 텍스트 굵고 검은색으로 통일 */
    h1, h2, h3, p, span, div, label {
        color: #000000 !important;
        font-weight: 700 !important;
    }

    /* 안내 배너 박스 */
    .notice-box {
        background-color: #BAE6FD;
        border-radius: 12px;
        padding: 10px 14px;
        text-align: center;
        font-size: 13px;
        margin-bottom: 10px;
        line-height: 1.4;
    }

    /* DB 상태 배지 박스 */
    .db-box {
        background-color: #F0F9FF;
        border: 1px solid #BAE6FD;
        border-radius: 10px;
        padding: 8px 12px;
        font-size: 13px;
        margin-bottom: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }

    /* 메인 화이트 카드 */
    .lotto-card {
        background-color: #FFFFFF;
        border: 2px solid #BAE6FD;
        border-radius: 20px;
        padding: 16px 12px;
        box-shadow: 0 4px 12px rgba(2, 132, 199, 0.08);
        margin-bottom: 14px;
    }

    /* 게임 한 줄 (A~E) */
    .game-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 8px 4px;
        border-bottom: 1px solid #E0F2FE;
    }
    .game-row:last-child {
        border-bottom: none;
    }

    /* A~E 라벨 배지 */
    .game-tag {
        background-color: #E0F2FE;
        color: #000000;
        width: 28px;
        height: 28px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 14px;
        font-weight: 800;
        flex-shrink: 0;
    }

    /* 로또 공 스타일 */
    .lotto-ball {
        width: 38px;
        height: 38px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 15px;
        font-weight: 800;
        color: #000000 !important;
        box-shadow: inset -2px -2px 4px rgba(0,0,0,0.12), inset 2px 2px 4px rgba(255,255,255,0.7);
    }

    /* 버튼 커스텀 */
    div.stButton > button {
        background-color: #7DD3FC !important;
        color: #000000 !important;
        border: none !important;
        border-radius: 14px !important;
        padding: 0.65rem 1rem !important;
        font-size: 16px !important;
        font-weight: 800 !important;
        width: 100%;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
    }
    div.stButton > button:hover {
        background-color: #38BDF8 !important;
    }

    /* 다운로드 버튼 커스텀 */
    div.stDownloadButton > button {
        background-color: #6EE7B7 !important;
        color: #000000 !important;
        border: none !important;
        border-radius: 14px !important;
        padding: 0.65rem 1rem !important;
        font-size: 15px !important;
        font-weight: 800 !important;
        width: 100%;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

HISTORY_FILE = "past_winning_history.json"


# 3. 동행복권 역대 당첨 번호 캐싱 및 동기화 함수
@st.cache_data(ttl=3600, show_spinner=False)
def load_and_sync_winning_history():
    saved_dict = {}
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                saved_dict = json.load(f)
        except Exception:
            saved_dict = {}

    base_date = datetime(2002, 12, 7)
    est_max_round = ((datetime.now() - base_date).days // 7) + 2

    updated = False
    consecutive_fails = 0

    for drw_no in range(1, est_max_round + 1):
        key = str(drw_no)
        if key in saved_dict:
            continue

        url = f"https://www.dhlottery.co.kr/common.do?method=getLottoNumber&drwNo={drw_no}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                res_data = json.loads(resp.read().decode("utf-8"))

            if res_data.get("returnValue") == "success":
                nums = sorted([res_data[f"drwtNo{i}"] for i in range(1, 7)])
                saved_dict[key] = nums
                updated = True
                consecutive_fails = 0
            else:
                consecutive_fails += 1
                if consecutive_fails >= 3:
                    break
        except Exception:
            consecutive_fails += 1
            if consecutive_fails >= 5:
                break

    if updated:
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(saved_dict, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    winning_sets = {tuple(sorted(v)) for v in saved_dict.values()}
    return winning_sets


def get_ball_style(num):
    if num is None:
        return "background-color: #F0F9FF; border: 1px solid #BAE6FD;"
    if 1 <= num <= 10:
        return "background-color: #FCD34D; border: 2px solid #D97706;"
    elif 11 <= num <= 20:
        return "background-color: #93C5FD; border: 2px solid #2563EB;"
    elif 21 <= num <= 30:
        return "background-color: #FCA5A5; border: 2px solid #DC2626;"
    elif 31 <= num <= 40:
        return "background-color: #CBD5E1; border: 2px solid #475569;"
    else:
        return "background-color: #86EFAC; border: 2px solid #16A34A;"


# 4. 세션 상태 초기화
if "games" not in st.session_state:
    st.session_state.games = []
if "skipped_count" not in st.session_state:
    st.session_state.skipped_count = 0

with st.spinner("동행복권 역대 당첨 번호 동기화 중..."):
    past_winning_sets = load_and_sync_winning_history()

# 5. 상단 헤더 & 안내 배너
st.markdown(
    """
    <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
        <span style="display:inline-block; width:16px; height:16px; border-radius:50%; background:#FBBF24; border:1px solid #000;"></span>
        <span style="display:inline-block; width:16px; height:16px; border-radius:50%; background:#60A5FA; border:1px solid #000;"></span>
        <span style="display:inline-block; width:16px; height:16px; border-radius:50%; background:#F87171; border:1px solid #000;"></span>
        <span style="font-size:24px; font-weight:900; margin-left:4px;">LOTTO 6/45</span>
    </div>
    <div class="notice-box">
        동행복권 공식 API 연동<br>
        역대 1등 당첨 조합을 제외한 번호를 추천합니다
    </div>
    """,
    unsafe_allow_html=True,
)

# 6. 동기화 상태 표시 & 새로고침
col_db1, col_db2 = st.columns([3.2, 1])
with col_db1:
    st.markdown(
        f'<div class="db-box">🛡️ 역대 1등 {len(past_winning_sets)}개 조합 제외 적용 중</div>',
        unsafe_allow_html=True,
    )
with col_db2:
    if st.button("최신화", key="refresh_db"):
        st.cache_data.clear()
        st.rerun()

# 7. 고정수 / 제외수 설정 영역 (모바일 접이식 패널)
with st.expander("⚙️ 고정수 / 제외수 설정 (터치하여 열기)"):
    fixed_nums = st.multiselect(
        "🟢 고정수 선택 (최대 5개)",
        options=list(range(1, 46)),
        max_selections=5,
        placeholder="반드시 포함할 번호 선택",
    )
    available_for_exclude = [n for n in range(1, 46) if n not in fixed_nums]
    excluded_nums = st.multiselect(
        "🔴 제외수 선택 (최대 35개)",
        options=available_for_exclude,
        max_selections=35,
        placeholder="제외할 번호 선택",
    )

f_txt = ",".join(map(str, sorted(fixed_nums))) if fixed_nums else "없음"
e_txt = f"{len(excluded_nums)}개" if excluded_nums else "없음"
st.markdown(
    f'<div style="font-size:14px; margin: 4px 0 8px 4px;">고정수: {f_txt} &nbsp;|&nbsp; 제외수: {e_txt}</div>',
    unsafe_allow_html=True,
)

# 8. 메인 로또 번호 카드 렌더링
tags = ["A", "B", "C", "D", "E"]
card_html = '<div class="lotto-card">'
for idx in range(5):
    row_nums = st.session_state.games[idx] if idx < len(st.session_state.games) else [None] * 6
    balls_html = ""
    for n in row_nums:
        style = get_ball_style(n)
        label = str(n) if n is not None else "•"
        balls_html += f'<div class="lotto-ball" style="{style}">{label}</div>'

    card_html += f"""
    <div class="game-row">
        <div class="game-tag">{tags[idx]}</div>
        {balls_html}
    </div>
    """
card_html += "</div>"
st.markdown(card_html, unsafe_allow_html=True)

# 9. 메인 추첨 버튼
if st.button("✨ 5게임 번호 추첨하기", key="draw_btn"):
    pool = [n for n in range(1, 46) if n not in excluded_nums and n not in fixed_nums]
    needed = 6 - len(fixed_nums)

    if len(pool) < needed:
        st.error("선택 가능한 번호가 부족합니다. 제외수를 줄여주세요.")
    else:
        games = []
        skipped = 0
        attempts = 0
        while len(games) < 5 and attempts < 5000:
            attempts += 1
            picked = sorted(list(fixed_nums) + random.sample(pool, needed))
            combo = tuple(picked)
            if combo in past_winning_sets:
                skipped += 1
                continue
            if combo in games:
                continue
            games.append(combo)

        st.session_state.games = [list(g) for g in games]
        st.session_state.skipped_count = skipped
        st.rerun()

# 10. 하단 저장 / 초기화 버튼 및 복사 텍스트
if st.session_state.games:
    st.markdown(
        f'<div style="text-align:center; font-size:14px; margin: 6px 0 10px 0;">✨ 추첨 완료! (역대 당첨 중복 {st.session_state.skipped_count}회 회피)</div>',
        unsafe_allow_html=True,
    )

    result_lines = [
        f"[{tags[i]}] " + " - ".join(f"{n:02d}" for n in game)
        for i, game in enumerate(st.session_state.games)
    ]
    result_text = "\n".join(result_lines)
    txt_file_content = (
        f"=== LOTTO 6/45 추첨 결과 ({datetime.now().strftime('%Y-%m-%d %H:%M')}) ===\n\n"
        + result_text
    )

    col_b1, col_b2 = st.columns(2)
    with col_b1:
        st.download_button(
            label="💾 텍스트 저장",
            data=txt_file_content,
            file_name=f"lotto_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain",
        )
    with col_b2:
        if st.button("↺ 초기화", key="reset_btn"):
            st.session_state.games = []
            st.session_state.skipped_count = 0
            st.rerun()

    st.markdown('<div style="font-size:13px; margin-top:8px;">📋 우측 상단 아이콘을 눌러 번호 복사:</div>', unsafe_allow_html=True)
    st.code(result_text, language=None)
else:
    st.markdown(
        '<div style="text-align:center; font-size:14px; margin-top:8px;">추첨 버튼을 눌러 행운의 번호를 확인하세요</div>',
        unsafe_allow_html=True,
    )