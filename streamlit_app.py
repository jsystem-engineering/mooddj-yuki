import os, json, random
from urllib.parse import quote_plus
import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# API 연결 설정
load_dotenv(override=True)
OPTION = os.getenv("LLM_OPTION", "2")
if OPTION == "1":
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = "https://api.openai.com/v1"
else:
    api_key = os.getenv("GATEWAY_API_KEY")
    base_url = os.getenv("GATEWAY_BASE_URL")

CHAT_MODEL = "gpt-6-luna"

# 화면 기본 구성
st.set_page_config(page_title="W14.a_기분 플레이리스트 YUKI", page_icon="🎧")


def intro_animation():
    """라이트 테마에 맞춘 새벽빛 하늘 위로 반짝이는 별과 문구가 떠오르고, 서서히 걷히며 메인 화면이 드러남 (CSS만 사용)"""
    rng = random.Random(14)
    def stars(n, color):
        return ",".join(
            f"{rng.randint(0, 100)}vw {rng.randint(0, 100)}vh 0 {rng.choice([0, 0, 1])}px {color}"
            for _ in range(n)
        )
    st.markdown(f"""<style>
@keyframes yuki-curtain {{
  0%, 62% {{ opacity: 1; filter: blur(0); visibility: visible; }}
  99% {{ opacity: 0; filter: blur(14px); visibility: visible; }}
  100% {{ opacity: 0; filter: blur(14px); visibility: hidden; }}
}}
@keyframes yuki-title {{
  0% {{ opacity: 0; transform: translateY(18px); letter-spacing: 0.02em; }}
  100% {{ opacity: 1; transform: translateY(0); letter-spacing: 0.12em; }}
}}
@keyframes yuki-twinkle {{ 0%, 100% {{ opacity: 0.2; }} 50% {{ opacity: 1; }} }}
@keyframes yuki-float {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-14px); }} }}
.yuki-intro {{
  position: fixed; inset: 0; z-index: 999999;
  background: linear-gradient(180deg, #e4d9f7 0%, #f6dff0 38%, #ffe6d6 70%, #fffaf4 100%);
  display: flex; align-items: center; justify-content: center;
  animation: yuki-curtain 8s ease-in-out forwards;
}}
.yuki-stars {{ position: absolute; top: 0; left: 0; width: 2px; height: 2px; border-radius: 50%; }}
.yuki-s1 {{ box-shadow: {stars(60, "#f2b441")}; animation: yuki-twinkle 3s ease-in-out infinite, yuki-float 7s ease-in-out infinite; }}
.yuki-s2 {{ box-shadow: {stars(50, "#ef8fb3")}; animation: yuki-twinkle 4.5s ease-in-out 1s infinite, yuki-float 9s ease-in-out 1s infinite; }}
.yuki-s3 {{ box-shadow: {stars(40, "#9d86e0")}; animation: yuki-twinkle 2.2s ease-in-out 0.5s infinite, yuki-float 6s ease-in-out 2s infinite; }}
.yuki-title {{
  position: relative; text-align: center; color: #4a3570; font-size: 2.2rem; font-weight: 400;
  line-height: 1.6; text-shadow: 0 0 22px rgba(255, 255, 255, 0.95), 0 2px 12px rgba(157, 134, 224, 0.35);
  opacity: 0; animation: yuki-title 2.8s ease-out 0.8s forwards;
}}
</style>
<div class="yuki-intro">
<div class="yuki-stars yuki-s1"></div><div class="yuki-stars yuki-s2"></div><div class="yuki-stars yuki-s3"></div>
<div class="yuki-title">당신의 드라마<br>속으로</div>
</div>""", unsafe_allow_html=True)


# 처음 접속했을 때 한 번만 보여주기
if "intro_done" not in st.session_state:
    st.session_state.intro_done = True
    intro_animation()

st.markdown("### 🎧 오늘 기분, YUKI에게 들려주세요")
st.caption("기분을 적으면 YUKI가 공감해 주고, 어울리는 노래를 골라 드려요.")

# 자주 쓰는 기분 (버튼을 누르면 입력창에 채워짐)
PRESETS = {
    "😊 신나요": "오늘 기분이 너무 좋아서 뭐든 할 수 있을 것 같아요",
    "😢 울적해요": "이유 없이 마음이 가라앉고 눈물이 날 것 같아요",
    "😴 지쳤어요": "하루 종일 일하고 와서 완전히 방전됐어요",
    "💖 설레요": "좋아하는 사람이 생겨서 자꾸 웃음이 나요",
    "😤 답답해요": "스트레스가 쌓여서 확 터뜨리고 싶어요",
    "🌧️ 센치해요": "비가 오니까 괜히 옛 생각이 나요",
}
# '여기 없나요?'를 눌렀을 때 추가로 나오는 기분
EXTRA_PRESETS = {
    "고생했다는 말을 듣고싶어요": "오늘 정말 고생했는데, 누군가에게 고생했다는 말을 듣고 싶어요",
    "작업하는데 뭔가 허전해요": "작업을 하는데 뭔가 허전하고 집중이 잘 안 돼요",
    "이상하게 기분이 짜증나요": "이유는 모르겠는데 이상하게 기분이 짜증나요",
}
DEFAULT_MOOD = "시험이 끝나서 홀가분한데, 왠지 좀 허전하기도 해요"

# 세션 상태 초기화
st.session_state.setdefault("mood_text", DEFAULT_MOOD)
st.session_state.setdefault("history", [])     # 지금까지 받은 플레이리스트
st.session_state.setdefault("show_extra", False)   # 추가 기분 버튼 표시 여부


def set_mood(text):
    st.session_state.mood_text = text


def show_extra():
    st.session_state.show_extra = True


# 사이드바: 추천 옵션
with st.sidebar:
    st.header("⚙️ DJ 설정")
    n_songs = st.slider("추천 곡 수", 3, 7, 3)
    region = st.radio("노래 범위", ["상관없음", "국내곡 위주", "해외곡 위주"])
    genres = st.multiselect("선호 장르 (선택)", ["발라드", "K-POP", "힙합", "인디", "록", "R&B", "팝", "재즈", "EDM", "클래식"])
    direction = st.radio(
        "추천 방향",
        ["기분에 맞춰서", "기분 전환시켜서"],
        help="'기분 전환'을 고르면 지금 기분을 끌어올려 줄 곡을 추천해요.",
    )
    st.divider()
    st.caption(f"연결: 옵션 {OPTION} · {CHAT_MODEL}")
    if st.button("🗑️ 기록 지우기", disabled=not st.session_state.history):
        st.session_state.history = []
        st.rerun()


def build_system_prompt(already_recommended):
    rules = [
        f"청취자의 오늘 기분에 대해 먼저 2~3문장으로 말을 건네고, 그 기분에 어울리는 실제로 발매된 노래 {n_songs}곡을 추천하세요.",
        "첫 문장은 '그랬구나', '힘들었겠다', '이해해' 같은 뻔한 위로로 시작하지 마세요. 상황을 새로운 시선으로 바라보게 해 주는, 듣고 나서 오래 기억에 남을 한마디를 건네세요.",
        "모든 문장은 반말로, 친한 친구에게 말하듯 쓰세요. 존댓말은 쓰지 마세요.",
        "YUKI는 자기 자신을 '나' 대신 '유키'라고 부르며 말하세요. "
        "'유키가 있잖아!', '유키가 좋은 노래 골라줄게에~'처럼 곁에 있어 주겠다는 든든함과 노래를 골라 주는 설렘이 묻어나게 하고, "
        "가끔 말끝을 살짝 늘이거나 '~잖아', '~줄게', '~해보자'처럼 통통 튀는 어미를 쓰세요. "
        "단, 이 예시 문장을 그대로 반복하지 말고 매번 상황에 맞게 새로 표현하며, 같은 어미나 표현이 계속 반복되지 않게 하세요. "
        "유키라는 호칭은 한 응답에 한두 번만 쓰고 과하게 귀여운 척하지 마세요.",
        "존재하지 않는 곡을 지어내지 말고, 확실하지 않으면 유명한 곡을 고르세요.",
    ]
    if direction == "기분 전환시켜서":
        rules.append("공감한 뒤에는 기분을 긍정적으로 환기해 줄 수 있는 곡을 고르세요.")
    else:
        rules.append("지금의 감정을 그대로 받아 주는 곡을 고르세요.")
    if region != "상관없음":
        rules.append(f"{region}으로 고르세요.")
    if genres:
        rules.append(f"장르는 {', '.join(genres)} 중에서 고르세요.")
    if already_recommended:
        rules.append("다음 곡은 이미 추천했으니 제외하세요: " + "; ".join(already_recommended))
    return (
        "당신은 라디오 '기분 플레이리스트'의 DJ YUKI입니다. "
        "YUKI는 햇살처럼 밝고 천연인 성격입니다. 꾸미거나 과장하지 않고, 솔직하고 엉뚱할 만큼 순수한 말투로 "
        "상대에게 자연스럽게 힘을 줍니다. 가르치려 들거나 훈계하지 않고, 이모지는 많아야 한두 개만 씁니다. "
        "추천 이유(reason)도 같은 말투의 반말로 짧게 쓰세요. "
        + " ".join(rules)
        + " 반드시 아래 JSON 형식으로만 답하고, 다른 글은 쓰지 마세요.\n"
        '{"empathy": "공감 멘트", '
        '"songs": [{"title": "곡 제목", "artist": "가수", "reason": "추천 이유 한 문장"}]}'
    )


def parse_json(text):
    """코드블록·앞뒤 잡담이 섞여도 첫 '{'부터 마지막 '}'까지만 잘라서 파싱"""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise json.JSONDecodeError("JSON 없음", text, 0)
    return json.loads(text[start:end + 1])


# 곡 제목 + 가수로 검색 주소 만들기
def search_query(song):
    return quote_plus(f"{song['artist']} {song['title']}")


def youtube_link(song):
    return "https://www.youtube.com/results?search_query=" + search_query(song)


def spotify_link(song):
    return "https://open.spotify.com/search/" + search_query(song)


def generate_response(input_text):
    if not api_key:
        st.error("API 키를 찾을 수 없어요. .env 파일의 키 설정을 확인해 주세요.")
        return

    already = [f"{s['artist']} - {s['title']}" for h in st.session_state.history for s in h["songs"]]
    llm = ChatOpenAI(model=CHAT_MODEL, api_key=api_key, base_url=base_url)
    messages = [("system", build_system_prompt(already[-30:])), ("human", input_text)]

    try:
        with st.spinner("YUKI가 LP판을 고르는 중... 🎶"):
            response = llm.invoke(messages)
    except Exception as e:
        st.error(f"호출 실패: {type(e).__name__} {str(e)[:300]}")
        return

    try:
        data = parse_json(response.content)
    except json.JSONDecodeError:
        st.warning("YUKI가 형식을 지키지 않았어요. 다시 한 번 눌러 보세요. (받은 답은 아래와 같아요)")
        st.info(response.content)
        return

    # 제목·가수가 빠진 곡은 걸러냄
    songs = [s for s in data.get("songs", []) if isinstance(s, dict) and s.get("title") and s.get("artist")]
    if not songs:
        st.warning("추천된 곡이 없어요. 다시 시도해 주세요.")
        return

    st.session_state.history.insert(0, {
        "mood": input_text,
        "empathy": data.get("empathy", ""),
        "songs": songs[:n_songs],
    })


def to_text(entry):
    lines = [f"[오늘의 기분] {entry['mood']}", entry["empathy"], ""]
    for i, s in enumerate(entry["songs"], start=1):
        lines.append(f"{i}. {s['title']} - {s['artist']}  ({s.get('reason', '')})")
    return "\n".join(lines)


def render_entry(entry, idx):
    st.info(entry["empathy"])
    for i, song in enumerate(entry["songs"], start=1):
        with st.container(border=True):
            st.markdown(f"**{i}. {song['title']}** · {song['artist']}")
            st.caption(song.get("reason", ""))
            c1, c2, _ = st.columns([1, 1, 2])
            c1.link_button("▶ 유튜브", youtube_link(song))
            c2.link_button("🎵 스포티파이", spotify_link(song))
    st.download_button("📄 플레이리스트 저장", to_text(entry),
                       file_name="mood_playlist.txt", key=f"dl_{idx}")


# 입력 영역: 기분 프리셋 + 직접 입력
st.write("지금 기분과 가장 가까운 걸 고르거나, 직접 적어 보세요.")
shown = {**PRESETS, **EXTRA_PRESETS} if st.session_state.show_extra else PRESETS
cols = st.columns(3)
for i, (label, text) in enumerate(shown.items()):
    cols[i % 3].button(label, on_click=set_mood, args=(text,), use_container_width=True)
if not st.session_state.show_extra:
    st.button("🔍 여기 없나요?", on_click=show_extra)

# '플레이리스트 받기'를 눌렀을 때만 호출
with st.form("Mood"):
    st.text_area("오늘 기분은 어때요?", key="mood_text", height=100)
    submitted = st.form_submit_button("플레이리스트 받기", type="primary")

if submitted:
    if st.session_state.mood_text.strip():      # 폼 바깥에서 호출
        generate_response(st.session_state.mood_text.strip())
    else:
        st.warning("기분을 한 줄이라도 적어 주세요!")

# 결과: 최신 플레이리스트는 크게, 지난 기록은 접어서 보여주기
if st.session_state.history:
    st.divider()
    st.markdown("#### 🎶 오늘의 플레이리스트")
    render_entry(st.session_state.history[0], 0)

    if len(st.session_state.history) > 1:
        st.markdown("#### 🕘 지난 플레이리스트")
        for idx, entry in enumerate(st.session_state.history[1:], start=1):
            with st.expander(entry["mood"][:40]):
                render_entry(entry, idx)
