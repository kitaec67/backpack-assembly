# ============================================================
# SmartPack — сбор рюкзака с учётом расписания и погоды
# ============================================================
import streamlit as st
import requests
import json
import os
import re
import copy
import datetime
import random
import gspread
from google.oauth2.service_account import Credentials

st.set_page_config(page_title="SmartPack", page_icon="🎒", layout="wide", initial_sidebar_state="expanded")

# ============================================================
# КОНСТАНТЫ
# ============================================================
SPREADSHEET_URL = "https://docs.google.com/spreadsheets/d/1H_z62UGc3UA6XLyOx_V1OnAsNEmOE1IW2YjGBlmigJI/edit?gid=0#gid=0"

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_data.json")

STREAK_BONUS        = 10      
ROUND_SCORE_BASE    = 50      
EXTRA_LIFE_PRICE    = 50
THEME_PRICE         = 150
TIP_PRICE           = 10
DEFAULT_MAX_LIVES   = 3

RAIN_CODES = {51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99}

ABBREVIATIONS = {
    "рус. яз":   "русский язык", "рус.яз":    "русский язык",
    "англ. яз":  "английский язык", "англ.яз":  "английский язык",
    "нем. яз":   "немецкий язык", "нем.яз":    "немецкий язык",
    "лит-ра":    "литература", "физ-ра":    "физкультура",
    "окр. мир":  "окружающий мир", "окр.мир":   "окружающий мир",
    "обж":       "обзр",
}

SHOP_THEMES = [
    {"id": "space",  "name": "🌌 Тема 'Космос'", "price": THEME_PRICE},
    {"id": "forest", "name": "🌿 Тема 'Лес'",    "price": THEME_PRICE},
]

TIPS = [
    "Собирайте рюкзак с вечера, чтобы утром не паниковать!",
    "Используйте разные цвета тетрадей для разных предметов — так их легче искать.",
    "Ставьте будильник на 10 минут раньше, чтобы точно не опоздать.",
    "Держите в рюкзаке запасную ручку и карандаш. Они всегда теряются в самый нужный момент!",
    "Сложите тяжелые учебники ближе к спине — так носить рюкзак легче.",
    "Заведите отдельную папку для распечаток и контрольных работ.",
    "Утром выпейте стакан воды — это помогает мозгу быстрее проснуться.",
    "Если не можете решить задачу, отложите её на 10 минут и вернитесь с новыми силами.",
    "Используйте стикеры, чтобы не забыть сделать важное задание.",
    "Перед сном повторите материал, который учили днем — так он запомнится лучше.",
    "Держите в пенале точилку и ластик. Мелочи, а спасают на контрольных.",
    "Не пытайтесь выучить всё за одну ночь. Лучше по 15 минут каждый день.",
    "Складывайте спортивную форму в отдельный мешок, чтобы она не пачкала учебники.",
    "Найдите себе учебную цель на неделю. Это мотивирует!",
    "Если вы устали, сделайте 5-минутную разминку, а потом возвращайтесь к урокам.",
]

DEFAULT_ITEMS_DB = {
    "Математика": ["Учебник Математика", "Тетрадь в клетку", "Линейка"],
    "Алгебра": ["Учебник Алгебра", "Тетрадь в клетку", "Калькулятор"],
    "Геометрия": ["Учебник Геометрия", "Циркуль и линейка", "Тетрадь"],
    "Вероятность и статистика": ["Учебник Вероятность и статистика", "Тетрадь в клетку", "Калькулятор"],
    "Русский язык": ["Учебник Русский язык", "Тетрадь в линейку", "Словарь"],
    "Литература": ["Учебник Литература", "Тетрадь", "Книга для чтения"],
    "Английский язык": ["Учебник English", "Workbook", "Словарь"],
    "Немецкий язык": ["Учебник Немецкий язык", "Рабочая тетрадь", "Словарь"],
    "Физика": ["Учебник Физика", "Сборник задач", "Тетрадь для лабораторных"],
    "Химия": ["Учебник Химия", "Тетрадь", "Таблица Менделеева"],
    "Биология": ["Учебник Биология", "Рабочая тетрадь", "Цветные карандаши"],
    "География": ["Учебник География", "Атлас и контурные карты", "Тетрадь"],
    "История": ["Учебник История", "Атлас и контурные карты", "Тетрадь"],
    "Обществознание": ["Учебник Обществознание", "Тетрадь", "Конституция РФ"],
    "Информатика": ["Рабочая тетрадь", "Флешка"],
    "ОБЗР": ["Учебник ОБЗР", "Тетрадь"],
    "Окружающий мир": ["Учебник Окружающий мир", "Тетрадь", "Цветные карандаши"],
    "Технология (труды)": ["Фартук / халат", "Материалы для поделок", "Тетрадь"],
    "ИЗО": ["Альбом", "Краски гуашь", "Кисточки и стаканчик"],
    "Музыка": ["Тетрадь для нот", "Учебник Музыка"],
    "Физкультура": ["Спортивная форма", "Кроссовки", "Бутылка воды"],
}

DEFAULT_SCHEDULE = {
    "Понедельник": ["Алгебра", "Русский язык", "Физкультура"],
    "Вторник": ["Физика", "Геометрия", "Информатика"],
    "Среда": ["Русский язык", "ИЗО", "Физкультура"],
    "Четверг": ["Алгебра", "Физика", "История"],
    "Пятница": ["Геометрия", "Информатика", "Английский язык"],
}

SUBJECT_GRADES = {
    "Математика": list(range(1, 7)), "Алгебра": list(range(7, 12)), "Геометрия": list(range(7, 12)),
    "Вероятность и статистика": list(range(7, 12)), "Русский язык": list(range(1, 12)),
    "Литература": list(range(5, 12)), "Английский язык": list(range(2, 12)),
    "Немецкий язык": list(range(2, 12)), "Физика": list(range(7, 12)), "Химия": list(range(8, 12)),
    "Биология": list(range(5, 12)), "География": list(range(5, 12)), "История": list(range(5, 12)),
    "Обществознание": list(range(6, 12)), "Информатика": list(range(7, 12)), "ОБЗР": list(range(8, 12)),
    "Окружающий мир": list(range(1, 5)), "Технология (труды)": list(range(1, 12)),
    "ИЗО": list(range(1, 9)), "Музыка": list(range(1, 9)), "Физкультура": list(range(1, 12)),
}

SUBJECT_STEMS = {
    "Математика": [r"\bматем"], "Алгебра": [r"\bалгеб"], "Геометрия": [r"\bгеомет"],
    "Вероятность и статистика": [r"\bвероятн", r"\bстатист"], "Русский язык": [r"\bрус\.?\s*яз", r"\bрусский"],
    "Литература": [r"\bлитерат", r"\bлит-?ра"], "Английский язык": [r"\bангл", r"\bингл"],
    "Немецкий язык": [r"\bнем"], "Физика": [r"\bфизик", r"\bфизик[аиу]"], "Химия": [r"\bхими"],
    "Биология": [r"\bбиолог", r"\bбиол"], "География": [r"\bгеограф", r"\bгеогр"],
    "История": [r"\bистор"], "Обществознание": [r"\bобществ"], "Информатика": [r"\bинформ", r"\bит"],
    "ОБЗР": [r"\bобзр", r"\bобж"], "Окружающий мир": [r"\bокружающ", r"\bокр\.?\s*мир"],
    "Технология (труды)": [r"\bтехнолог", r"\bтруд"], "ИЗО": [r"\bизо\b", r"\bизобраз"],
    "Музыка": [r"\bмузык"], "Физкультура": [r"\bфизкультур", r"\bфиз-?ра", r"\bфизра"],
}

WEATHER_CODES = {
    0: "Ясно", 1: "Малооблачно", 2: "Облачно", 3: "Пасмурно", 45: "Туман", 48: "Иней",
    51: "Слабая морось", 53: "Морось", 55: "Сильная морось", 61: "Слабый дождь", 63: "Дождь",
    65: "Сильный дождь", 71: "Слабый снег", 73: "Снег", 75: "Сильный снег", 77: "Снежные зёрна",
    80: "Слабый ливень", 81: "Ливень", 82: "Сильный ливень", 85: "Снегопад", 86: "Сильный снегопад",
    95: "Гроза", 96: "Гроза с градом", 99: "Сильная гроза с градом",
}

# ============================================================
# ФУНКЦИИ
# ============================================================
def get_gspread_client():
    scopes = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    creds_dict = dict(st.secrets["gcp_service_account"])
    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    return gspread.authorize(creds)

def load_user_data(user_id):
    items = copy.deepcopy(DEFAULT_ITEMS_DB)
    sched = copy.deepcopy(DEFAULT_SCHEDULE)
    total_score, active_theme, unlocked, max_lives, streak = 0, "default", ["default"], DEFAULT_MAX_LIVES, 1
    last_login = str(datetime.date.today())
    grade, class_letter = 7, "А"
    err = None
    try:
        gc = get_gspread_client()
        sh = gc.open_by_url(SPREADSHEET_URL)
        worksheet = sh.sheet1
        cell = worksheet.find(user_id)
        if cell:
            cell_value = worksheet.cell(cell.row, 2).value
            if cell_value:
                data = json.loads(cell_value)
                items.update(data.get("items_db", {}))
                sched         = data.get("schedule", sched)
                total_score   = data.get("total_score", 0)
                active_theme  = data.get("active_theme", "default")
                unlocked      = data.get("unlocked_themes", ["default"])
                max_lives     = data.get("max_lives", DEFAULT_MAX_LIVES)
                streak        = data.get("streak", 1)
                last_login    = data.get("last_login", last_login)
                grade         = data.get("grade", 7)
                class_letter  = data.get("class_letter", "А")
    except Exception as e:
        if "not found" not in str(e).lower() and "APIError" not in str(e):
            err = f"Ошибка загрузки: {e}"
    return items, sched, total_score, active_theme, unlocked, max_lives, streak, last_login, grade, class_letter, err

def save_user_data():
    user_id = st.session_state.get("user_id")
    if not user_id: return
    try:
        gc = get_gspread_client()
        sh = gc.open_by_url(SPREADSHEET_URL)
        worksheet = sh.sheet1
        data = {
            "items_db": st.session_state.items_db, "schedule": st.session_state.schedule,
            "total_score": st.session_state.total_score, "active_theme": st.session_state.active_theme,
            "unlocked_themes": st.session_state.unlocked_themes, "max_lives": st.session_state.max_lives,
            "streak": st.session_state.streak, "last_login": st.session_state.last_login,
            "grade": st.session_state.grade, "class_letter": st.session_state.class_letter
        }
        json_string = json.dumps(data, ensure_ascii=False)
        cell = worksheet.find(user_id)
        if cell:
            worksheet.update_cell(cell.row, 2, json_string)
        else:
            worksheet.append_row([user_id, json_string])
    except Exception as e:
        st.error(f"Не удалось сохранить: {e}")

def get_rank(score):
    if score < 100: return "🐣 Новичок"
    if score < 300: return "🎒 Опытный сборщик"
    if score < 600: return "🚀 Мастер рюкзаков"
    return "👑 Гуру расписания"

def normalize_message(text: str) -> str:
    text = text.lower()
    for abbr, full in ABBREVIATIONS.items():
        text = text.replace(abbr, full)
    return text

def find_subjects(text: str, grade: int = None, restrict_to=None):
    text = text.lower()
    found = []
    for subject, stems in SUBJECT_STEMS.items():
        if subject not in st.session_state.items_db: continue
        if restrict_to is not None:
            if subject not in restrict_to: continue
        else:
            if grade is not None and grade not in SUBJECT_GRADES.get(subject, []): continue
        if any(re.search(stem, text) for stem in stems):
            if subject not in found: found.append(subject)
    return found

def process_teacher_message(base_lessons, message: str, grade: int):
    lessons = list(base_lessons)
    added_items, logs = [], []
    if not message.strip(): return lessons, added_items, logs
    text = normalize_message(message)
    clauses = [c.strip() for c in re.split(r"[.,;!?\n]+", text) if c.strip()]
    for clause in clauses:
        m = re.search(r"вместо\s+(.+?)\s+будет\s+(.+)", clause)
        if m:
            for s in find_subjects(m.group(1), restrict_to=lessons):
                cnt = lessons.count(s)
                if cnt:
                    lessons[:] = [l for l in lessons if l != s]
                    logs.append(f"❌ Убран урок **{s}**" + (f" (×{cnt})" if cnt > 1 else ""))
            for s in find_subjects(m.group(2), grade=grade):
                if s not in lessons:
                    lessons.append(s); logs.append(f"➕ Добавлен урок **{s}**")
            continue
        if "не будет" in clause or "отмен" in clause:
            for s in find_subjects(clause, restrict_to=lessons):
                cnt = lessons.count(s)
                if cnt:
                    lessons[:] = [l for l in lessons if l != s]
                    logs.append(f"❌ Убран урок **{s}**" + (f" (×{cnt})" if cnt > 1 else ""))
            continue
        for s in find_subjects(clause, grade=grade):
            if s not in lessons:
                lessons.append(s); logs.append(f"➕ Добавлен урок **{s}**")
    for keyword, item_name in {"лыж": "Лыжи", "гуаш": "Гуашь", "циркул": "Циркуль", "сменк": "Сменка", "деньг": "Деньги", "зонт": "Зонт"}.items():
        if keyword in text:
            added_items.append((item_name, "Сообщение учителя"))
            logs.append(f"🎒 Добавлена вещь: **{item_name}**")
    return lessons, added_items, logs

@st.cache_data(ttl=1800, show_spinner=False)
def get_weather_tomorrow(city: str):
    city = city.strip()
    if not city: return "—", "Введите город", None
    try:
        g = requests.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": city, "count": 1, "language": "ru"}, timeout=5).json()
        if not g.get("results"): return "н/д", f"Город «{city}» не найден", None
        lat, lon = g["results"][0]["latitude"], g["results"][0]["longitude"]
        w = requests.get("https://api.open-meteo.com/v1/forecast", params={"latitude": lat, "longitude": lon, "daily": "temperature_2m_max,temperature_2m_min,weather_code", "timezone": "auto", "forecast_days": 2}, timeout=5).json()
        daily = w.get("daily", {})
        if daily.get("time") and len(daily["time"]) > 1:
            t_max, t_min = round(daily["temperature_2m_max"][1]), round(daily["temperature_2m_min"][1])
            code = daily["weather_code"][1]
            temp_str = f"Днём: {'+' if t_max > 0 else ''}{t_max}°C, Ночью: {'+' if t_min > 0 else ''}{t_min}°C"
            return temp_str, WEATHER_CODES.get(code, "Прогноз"), code
        return "н/д", "Нет данных", None
    except: return "н/д", "Ошибка сети", None

@st.cache_data
def get_theme_css(theme: str) -> str:
    if theme == "space":
        return """
        <style>
            .stApp { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); color-scheme: dark; }
            [data-testid="stSidebar"] { background-color: #1a1a2e; }
            .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp label, .stApp span { color: #e0e0e0 !important; }
            [data-testid="stMetricValue"] { color: #ffffff !important; }
            [data-testid="stMetricLabel"] { color: #cccccc !important; }
        </style>
        """
    if theme == "forest":
        return """
        <style>
            .stApp { background: linear-gradient(135deg, #d4edda, #c3e6cb); color-scheme: light; }
            [data-testid="stSidebar"] { background-color: #2d6a4f; }
            .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp label, .stApp span { color: #1b4332 !important; }
            [data-testid="stSidebar"] p, [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] span { color: #ffffff !important; }
            [data-testid="stMetricValue"] { color: #1b4332 !important; }
            .stButton>button { background-color: #40916c; color: white; border: none; }
            .stButton>button:hover { background-color: #1b4332; }
        </style>
        """
    return ""

def queue_toast(msg: str, icon: str = "ℹ️"):
    st.session_state.toasts.append((msg, icon))

def flush_toasts():
    for msg, icon in st.session_state.toasts:
        st.toast(msg, icon=icon)
    st.session_state.toasts = []
def inject_snow():
    import random
    snowflakes = ""
    # Генерируем 50 снежинок со случайными параметрами
    for _ in range(50):
        left = random.randint(0, 100)
        duration = random.uniform(3.0, 8.0)
        delay = random.uniform(0, 5)
        size = random.randint(3, 8)
        opacity = random.uniform(0.3, 0.8)
        snowflakes += f'<div class="snowflake" style="left:{left}vw; animation-duration:{duration}s; animation-delay:-{delay}s; width:{size}px; height:{size}px; opacity:{opacity};"></div>'
    
    snow_html = f"""
    <style>
        .snow-container {{
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            pointer-events: none; /* Пропускает клики сквозь снег */
            z-index: 9999;
            overflow: hidden;
        }}
        .snowflake {{
            position: absolute;
            top: -10px;
            background-color: white;
            border-radius: 50%;
            filter: blur(1px);
            animation-name: fall;
            animation-timing-function: linear;
            animation-iteration-count: infinite;
        }}
        @keyframes fall {{
            0% {{ transform: translateY(-10vh) translateX(0); }}
            100% {{ transform: translateY(110vh) translateX(20px); }}
        }}
    </style>
    <div class="snow-container">{snowflakes}</div>
    """
    st.markdown(snow_html, unsafe_allow_html=True)

# ============================================================
# 1. АВТОРИЗАЦИЯ С АВТОМАТИЧЕСКИМ ВХОДОМ (ЧЕРЕЗ ССЫЛКУ)
# ============================================================
if "user_id" not in st.session_state and "uid" in st.query_params:
    user_id = st.query_params["uid"]
    st.session_state.user_id = user_id
    st.session_state.user_name = user_id.rsplit("_", 1)[0]
    st.rerun()

if "user_id" not in st.session_state:
    st.title("🎒 SmartPack")
    st.info("👋 Добро пожаловать! Введите имя и придумайте 4-значный код. Если вы уже играли, введите имя и код, которые вводили раньше.")
    
    with st.form("login_form"):
        name_input = st.text_input("Ваше имя:")
        pin_input = st.text_input("Секретный код (4 цифры):", type="password", max_chars=4)
        submit = st.form_submit_button("Войти в приложение")
        
        if submit:
            name = name_input.strip()
            pin = pin_input.strip()
            if not name or not pin.isdigit() or len(pin) != 4:
                st.error("Пожалуйста, введите имя и 4-значный код (только цифры).")
            else:
                new_uid = f"{name}_{pin}"
                st.session_state.user_id = new_uid
                st.session_state.user_name = name
                st.query_params["uid"] = new_uid
                st.rerun()
    st.stop()

# ============================================================
# 2. ЗАГРУЗКА ДАННЫХ
# ============================================================
if "items_db" not in st.session_state:
    (_items, _sched, _score, _active, _unlocked, _max_lives, _streak, _last_login, _grade, _class_letter, _err) = load_user_data(st.session_state.user_id)
    
    st.session_state.items_db, st.session_state.schedule = _items, _sched
    st.session_state.total_score, st.session_state.active_theme = _score, _active
    st.session_state.unlocked_themes, st.session_state.max_lives = _unlocked, _max_lives
    st.session_state.streak, st.session_state.last_login = _streak, _last_login
    st.session_state.grade, st.session_state.class_letter = _grade, _class_letter
    
    if _err: st.session_state["load_error"] = _err

for _k, _v in {
    "active_theme": "default", "unlocked_themes": ["default"], "max_lives": DEFAULT_MAX_LIVES, 
    "total_score": 0, "streak": 1, "last_login": str(datetime.date.today()), 
    "toasts": [], "city": "Пермь", "grade": 7, "class_letter": "А"
}.items():
    if _k not in st.session_state: st.session_state[_k] = _v

# ============================================================
# 3. СТРИКИ
# ============================================================
today_str, yesterday_str = str(datetime.date.today()), str(datetime.date.today() - datetime.timedelta(days=1))
if st.session_state.last_login != today_str:
    if st.session_state.last_login == yesterday_str:
        st.session_state.streak += 1
        st.session_state.total_score += STREAK_BONUS
        queue_toast(f"🔥 Отличная работа! Вы заходите {st.session_state.streak} дней подряд. +{STREAK_BONUS} очков!", icon="🎁")
    else:
        st.session_state.streak = 1
    st.session_state.last_login = today_str
    save_user_data()

# ============================================================
# 4. КРАСИВЫЙ ИНТЕРФЕЙС (CSS + ЦЕНТРИРОВАНИЕ)
# ============================================================
st.markdown("""
<style>
    /* ЦЕНТРИРУЕМ КОНТЕНТ И ОГРАНИЧИВАЕМ ШИРИНУ */
    .block-container {
        max-width: 1100px !important; 
        padding-top: 2rem !important;
        padding-bottom: 2rem !important;
        margin: 0 auto !important;
    }

    @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;800&display=swap');
    html, body, [class*="css"] { font-family: 'Nunito', sans-serif; }
    #MainMenu, footer, .stDeployButton { visibility: hidden; display: none; }
    
    /* Кнопки */
    .stButton>button {
        border-radius: 12px; border: none; background-color: #00796b; color: white;
        font-weight: 600; padding: 10px 24px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: all 0.3s ease;
    }
    .stButton>button:hover { transform: translateY(-2px); box-shadow: 0 6px 12px rgba(0,0,0,0.15); background-color: #00897b; color: white; }
    
    /* Чекбоксы */
    .stCheckbox { background: rgba(128,128,128,0.05); padding: 10px 15px; border-radius: 10px; margin-bottom: 5px; transition: transform 0.2s; }
    .stCheckbox:hover { transform: translateX(5px); background: rgba(128,128,128,0.1); }
</style>
""", unsafe_allow_html=True)

css = get_theme_css(st.session_state.active_theme)
if css: st.markdown(css, unsafe_allow_html=True)

# ============================================================
# 5. БОКОВАЯ ПАНЕЛЬ
# ============================================================
with st.sidebar:
    if "load_error" in st.session_state: st.warning(st.session_state.pop("load_error"))
    
    st.checkbox("❄️ Включить снегопад", value=st.session_state.get("snow_enabled", True), key="snow_enabled")

    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #00796b, #4db6ac); padding: 20px; border-radius: 15px; color: white; text-align: center; box-shadow: 0 4px 10px rgba(0,0,0,0.2); margin-bottom: 20px;">
        <h3 style="margin-top: 0; color: white !important; margin-bottom: 5px;">👤 {st.session_state.user_name}</h3>
        <div style="display: flex; justify-content: space-around; margin-top: 15px;">
            <div>
                <div style="font-size: 12px; opacity: 0.8;">🏆 ОЧКИ</div>
                <div style="font-size: 22px; font-weight: bold;">{st.session_state.total_score}</div>
            </div>
            <div>
                <div style="font-size: 12px; opacity: 0.8;">🔥 СЕРИЯ</div>
                <div style="font-size: 22px; font-weight: bold;">{st.session_state.streak} дн.</div>
            </div>
        </div>
        <div style="margin-top: 15px; font-size: 14px; background: rgba(255,255,255,0.2); padding: 5px; border-radius: 20px;">
            {get_rank(st.session_state.total_score)}
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.header("🎓 Профиль ученика")
    
    def update_class_letter():
        st.session_state.class_letter = st.session_state.class_letter_input.strip()
        save_user_data()
        
    grade = st.selectbox(
        "Параллель (Класс):", 
        options=list(range(1, 12)), 
        index=st.session_state.grade - 1, 
        key="grade", 
        on_change=save_user_data
    )
    
    st.text_input(
        "Буква класса:", 
        value=st.session_state.class_letter, 
        key="class_letter_input", 
        on_change=update_class_letter
    )

    st.divider()
    st.header("🌤 Погода на завтра")
    with st.form("weather_form", clear_on_submit=False):
        new_city = st.text_input("Город:", value=st.session_state.city)
        if st.form_submit_button("🌤 Обновить погоду"):
            st.session_state.city = new_city.strip() or "Пермь"

    temp_str, desc, weather_code = get_weather_tomorrow(st.session_state.city)
    st.info(f"**{st.session_state.city}**\n\n{temp_str}\n\n{desc}")

    st.divider()
    if st.button("🚪 Выйти / Сменить профиль", use_container_width=True):
        st.query_params.clear() 
        st.session_state.clear()
        st.rerun()

# ============================================================
# 6. ГЛАВНАЯ СТРАНИЦА
# ============================================================
now = datetime.datetime.now()
greeting = "Доброе утро! ☀️" if 5 <= now.hour < 12 else ("Добрый день! 🌤" if 12 <= now.hour < 18 else "Добрый вечер! 🌙")

st.markdown(f"""
<div style="background: rgba(0, 121, 107, 0.1); border-left: 5px solid #00796b; padding: 15px 20px; border-radius: 10px; margin-bottom: 20px;">
    <h1 style="margin: 0; font-size: 28px;">🎒 SmartPack</h1>
    <p style="margin: 5px 0 0 0; font-size: 16px;">{greeting} Пора собирать рюкзак на завтра!</p>
</div>
""", unsafe_allow_html=True)

flush_toasts()

tab1, tab2, tab3, tab4, tab5 = st.tabs(["🎒 Сбор рюкзака", "📅 Расписание", "⚙️ Настройки", "🎮 Мини-игра", "🛍️ Магазин"])

# ================= ВКЛАДКА 1 =================
with tab1:
    day = st.radio("📅 Выберите день:", list(st.session_state.schedule.keys()), horizontal=True)
    teacher_msg = st.text_area("Сообщение от учителя (если есть):", placeholder="Вместо алгебры будет химия...")
    final_lessons, extra_items, logs = process_teacher_message(st.session_state.schedule[day], teacher_msg, st.session_state.grade)

    if logs:
        with st.expander("🧠 Лог изменений", expanded=True):
            for log in logs: st.write(log)

    st.info(f"**Уроки на {day.lower()}:** {', '.join(final_lessons) if final_lessons else 'Нет уроков'}")
    all_items, added_names = [], set()
    for lesson in final_lessons:
        for item in st.session_state.items_db.get(lesson, []):
            if item not in added_names: all_items.append((item, lesson)); added_names.add(item)
    for item, source in extra_items:
        if item not in added_names: all_items.append((item, source)); added_names.add(item)

    if weather_code in RAIN_CODES and "Зонт" not in added_names:
        all_items.append(("Зонт", "Завтра дождь")); added_names.add("Зонт")
    night_match = re.search(r"Ночью:\s*(-\d+)", temp_str)
    if night_match and int(night_match.group(1)) <= -10 and "Шапка и перчатки" not in added_names:
        all_items.append(("Шапка и перчатки", f"Ночью {night_match.group(1)}°C")); added_names.add("Шапка и перчатки")

    st.subheader("✅ Чек-лист")
    if st.button("🔄 Сбросить галочки"):
        for k in list(st.session_state.keys()):
            if k.startswith("chk_"): del st.session_state[k]
        st.rerun()

    checked = 0
    for idx, (item, source) in enumerate(all_items):
        if st.checkbox(f"**{item}** — *{source}*", key=f"chk_{day}_{idx}_{item}"): checked += 1
    st.progress(checked / len(all_items) if all_items else 0.0, text=f"Собрано {checked} из {len(all_items)}")

# ================= ВКЛАДКА 2 =================
with tab2:
    st.subheader("📅 Ваше расписание на неделю")
    days_ru = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
    today_name = days_ru[datetime.datetime.now().weekday()]
    max_lessons = max([len(l) for l in st.session_state.schedule.values()] + [0])
    table_html = """<style>
        .schedule-wrapper { overflow-x: auto; width: 100%; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); -webkit-overflow-scrolling: touch; }
        .custom-table { width: 100%; min-width: 600px; border-collapse: collapse; text-align: center; color-scheme: light dark; }
        .custom-table th, .custom-table td { padding: 12px 8px; border: 1px solid var(--secondary-background-color, #ddd); color: var(--text-color, #333) !important; }
        .custom-table th { background-color: var(--primary-color, #00796b); color: #ffffff !important; font-weight: bold; }
        .custom-table .today-header { background-color: #4CAF50; color: #ffffff !important; }
        .custom-table .lesson-num { font-weight: bold; background-color: var(--secondary-background-color, #f0f2f6); }
        .custom-table .empty-cell { color: var(--text-color, #999) !important; opacity: 0.5; }
        .custom-table .today-cell { background-color: rgba(76, 175, 80, 0.15) !important; font-weight: bold; }
        .custom-table tr:nth-child(even) td:not(.today-cell):not(.lesson-num) { background-color: var(--background-color, #fff); }
        .custom-table tr:nth-child(odd) td:not(.today-cell):not(.lesson-num) { background-color: var(--secondary-background-color, #f9f9f9); }
    </style><div class="schedule-wrapper"><table class="custom-table">"""
    table_html += "<tr><th>Урок</th>"
    for day_name in st.session_state.schedule.keys():
        if day_name == today_name: table_html += f"<th class='today-header'>🔥 {day_name}</th>"
        else: table_html += f"<th>{day_name}</th>"
    table_html += "</tr>"
    for i in range(max_lessons):
        table_html += "<tr>"
        table_html += f"<td class='lesson-num'>{i + 1}</td>"
        for day_name, lessons in st.session_state.schedule.items():
            lesson = lessons[i] if i < len(lessons) else "—"
            cell_class = ("today-cell" if (day_name == today_name and lesson != "—") else ("empty-cell" if lesson == "—" else ""))
            table_html += f"<td class='{cell_class}'>{lesson}</td>"
        table_html += "</tr>"
    table_html += "</table></div>"
    st.markdown(table_html, unsafe_allow_html=True)

# ================= ВКЛАДКА 3 =================
with tab3:
    st.subheader("⚙️ Настройка расписания")
    edit_day = st.radio("День:", list(st.session_state.schedule.keys()), horizontal=True, key="edit_day")
    allowed = [s for s in st.session_state.items_db.keys() if st.session_state.grade in SUBJECT_GRADES.get(s, [])]
    opts = ["— Нет —"] + allowed
    curr_lessons = st.session_state.schedule[edit_day]
    count = st.number_input("Количество уроков:", min_value=0, max_value=12, value=len(curr_lessons), key=f"c_{edit_day}")
    invalid = [s for s in curr_lessons if s not in allowed]
    if invalid: st.warning(f"⚠️ В расписании есть предметы не для {st.session_state.grade} класса: {', '.join(sorted(set(invalid)))}. Их можно заменить ниже.")
    new_sched = []
    for i in range(int(count)):
        d_val = curr_lessons[i] if i < len(curr_lessons) else "— Нет —"
        d_idx = opts.index(d_val) if d_val in opts else 0
        ch = st.selectbox(f"{i + 1}-й урок:", options=opts, index=d_idx, key=f"sl_{edit_day}_{i}")
        if ch != "— Нет —": new_sched.append(ch)
    if st.button("💾 Сохранить расписание"):
        st.session_state.schedule[edit_day] = new_sched
        save_user_data(); queue_toast("✅ Расписание сохранено!", icon="🎒"); st.rerun()
    st.divider()
    st.subheader("🎒 Настройка вещей")
    subj = st.selectbox("Предмет:", options=list(st.session_state.items_db.keys()))
    items_str = st.text_input("Вещи (через запятую):", value=", ".join(st.session_state.items_db[subj]))
    if st.button("✏️ Обновить вещи"):
        st.session_state.items_db[subj] = [x.strip() for x in items_str.split(",") if x.strip()]
        save_user_data(); queue_toast("✅ Вещи обновлены!", icon="📝"); st.rerun()

# ================= ВКЛАДКА 4 =================
with tab4:
    st.subheader("🎮 Тренировка сборки рюкзака")
    for _k, _v in {"game_lives": st.session_state.max_lives, "game_score": 0, "game_round": 1, "game_items": [], "game_needed": [], "game_collected": [], "game_lessons": [], "game_finished": False, "show_balloons": False}.items():
        if _k not in st.session_state: st.session_state[_k] = _v
    if st.session_state.game_finished and st.session_state.game_lives > 0: st.session_state.game_finished = False
    if st.session_state.get("show_balloons"): st.balloons(); st.session_state.show_balloons = False

    def start_new_round():
        st.session_state.game_needed, st.session_state.game_lessons, st.session_state.game_collected = [], [], []
        available_days = [d for d, ls in st.session_state.schedule.items() if ls]
        if not available_days: return
        random_day = random.choice(available_days)
        day_lessons = list(set(st.session_state.schedule[random_day]))
        num_lessons = min(len(day_lessons), st.session_state.game_round + 1, 4)
        chosen_lessons = random.sample(day_lessons, num_lessons)
        for lesson in chosen_lessons:
            items = st.session_state.items_db.get(lesson, ["Тетрадь"])
            picked = random.choice(items)
            if picked not in st.session_state.game_needed:
                st.session_state.game_needed.append(picked)
                st.session_state.game_lessons.append(lesson)
        all_possible = list({item for items in st.session_state.items_db.values() for item in items})
        distractors = [i for i in all_possible if i not in st.session_state.game_needed]
        n_dist = len(st.session_state.game_needed)
        picked_dist = random.sample(distractors, min(n_dist, len(distractors)))
        st.session_state.game_items = list(set(st.session_state.game_needed + picked_dist))
        random.shuffle(st.session_state.game_items)

    if not st.session_state.game_items and not st.session_state.game_finished:
        available_days = [d for d, ls in st.session_state.schedule.items() if ls]
        if not available_days: st.warning("⚠️ Сначала заполните расписание в разделе «Расписание», чтобы играть.")
        else: start_new_round()

    if not st.session_state.game_finished:
        col1, col2, col3 = st.columns(3)
        col1.metric("❤️ Жизни", f"{st.session_state.game_lives} / {st.session_state.max_lives}")
        col2.metric("⭐ Очки за игру", st.session_state.game_score)
        col3.metric("🔥 Уровень", st.session_state.game_round)
        st.info("**Задание:** Собери рюкзак. Найди вещи для этих предметов!")
        st.markdown(" ".join([f"`{l}`" for l in st.session_state.game_lessons]))
        st.divider()
        remaining_items = [i for i in st.session_state.game_items if i not in st.session_state.game_collected]
        cols = st.columns(3)
        for idx, item in enumerate(remaining_items):
            col = cols[idx % 3]
            if col.button(item, use_container_width=True, key=f"game_btn_{idx}_{item}"):
                if item in st.session_state.game_needed:
                    st.session_state.game_collected.append(item)
                    queue_toast(f"✅ Верно! {item} пригодится.", icon="🎒")
                    if len(st.session_state.game_collected) == len(st.session_state.game_needed):
                        st.session_state.show_balloons = True
                        earned = ROUND_SCORE_BASE * st.session_state.game_round
                        st.session_state.game_score += earned
                        st.session_state.total_score += earned
                        save_user_data()
                        st.session_state.game_round += 1
                        st.session_state.game_items, st.session_state.game_needed, st.session_state.game_collected, st.session_state.game_lessons = [], [], [], []
                    st.rerun()
                else:
                    st.session_state.game_lives = max(0, st.session_state.game_lives - 1)
                    queue_toast(f"❌ Ой! «{item}» сейчас не пригодится.", icon="🚫")
                    if st.session_state.game_lives <= 0: st.session_state.game_finished = True
                    st.rerun()
    else:
        st.error("💀 Игра окончена! Ты потерял все жизни.")
        st.write(f"Твой итоговый счет: **{st.session_state.game_score}** очков.")
        if st.button("🔄 Начать заново", type="primary"):
            st.session_state.game_lives, st.session_state.game_score, st.session_state.game_round = st.session_state.max_lives, 0, 1
            st.session_state.game_items, st.session_state.game_needed, st.session_state.game_collected, st.session_state.game_lessons, st.session_state.game_finished = [], [], [], [], False
            st.rerun()

# ================= ВКЛАДКА 5 =================
with tab5:
    st.subheader("🛍️ Магазин наград")
    st.write(f"У вас на счету: **{st.session_state.total_score}** очков.")

    def render_theme_shop(col, theme: dict):
        with col:
            with st.container(border=True):
                st.markdown(f"### {theme['name']}")
                tid = theme["id"]
                st.write("") 
                if tid not in st.session_state.unlocked_themes:
                    if st.button(f"Купить за {theme['price']} очков", key=f"buy_{tid}", use_container_width=True):
                        if st.session_state.total_score >= theme["price"]:
                            st.session_state.total_score -= theme["price"]
                            st.session_state.unlocked_themes.append(tid)
                            st.session_state.active_theme = tid
                            save_user_data(); queue_toast("✅ Тема куплена и включена!", icon="🎨"); st.rerun()
                        else: st.error("Недостаточно очков!")
                else:
                    if st.session_state.active_theme == tid:
                        st.success("✅ Активно")
                        if st.button("Выключить тему", key=f"disable_{tid}", use_container_width=True):
                            st.session_state.active_theme = "default"
                            save_user_data(); st.rerun()
                    else:
                        st.info("✅ Куплено")
                        if st.button("Включить тему", key=f"enable_{tid}", use_container_width=True):
                            st.session_state.active_theme = tid
                            save_user_data(); st.rerun()

    col1, col2 = st.columns(2, gap="large")
    
    with col1:
        with st.container(border=True):
            st.markdown("### ❤️ Увеличить запас жизней")
            st.write(f"Увеличивает максимальный запас жизней на 1. Сейчас: **{st.session_state.max_lives}**")
            st.write("")
            if st.button(f"Купить за {EXTRA_LIFE_PRICE} очков", key="buy_life", use_container_width=True):
                if st.session_state.total_score >= EXTRA_LIFE_PRICE:
                    st.session_state.total_score -= EXTRA_LIFE_PRICE
                    st.session_state.max_lives += 1
                    st.session_state.game_lives = min(st.session_state.game_lives + 1, st.session_state.max_lives)
                    if st.session_state.game_lives > 0 and st.session_state.game_finished: st.session_state.game_finished = False
                    save_user_data(); queue_toast("❤️ Запас жизней увеличен!", icon="💪"); st.rerun()
                else: st.error("Недостаточно очков!")
                
    render_theme_shop(col2, SHOP_THEMES[0])

    col3, col4 = st.columns(2, gap="large")
    render_theme_shop(col3, SHOP_THEMES[1])
    
    with col4:
        with st.container(border=True):
            st.markdown("### 🎁 Секретный совет")
            st.write("Покупает случайный школьный лайфхак.")
            st.write("")
            if st.button(f"Купить за {TIP_PRICE} очков", key="buy_tip", use_container_width=True):
                if st.session_state.total_score >= TIP_PRICE:
                    st.session_state.total_score -= TIP_PRICE
                    save_user_data(); queue_toast(random.choice(TIPS), icon="💡"); st.rerun()
                else: st.error("Недостаточно очков!")
                # ============================================================
# 8. ЗИМНЯЯ АТМОСФЕРА
# ============================================================
if st.session_state.get("snow_enabled", True):
    inject_snow()
