import streamlit as st
import requests
import json
import os
import re
import copy
import urllib.parse
import datetime
import random

st.set_page_config(page_title="SmartPack", page_icon="🎒", layout="wide")

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_data.json")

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
    "Физкультура": ["Спортивная форма", "Кроссовки", "Бутылка воды"]
}

DEFAULT_SCHEDULE = {
    "Понедельник": ["Алгебра", "Русский язык", "Физкультура"],
    "Вторник": ["Физика", "Геометрия", "Информатика"],
    "Среда": ["Русский язык", "ИЗО", "Физкультура"],
    "Четверг": ["Алгебра", "Физика", "История"],
    "Пятница": ["Геометрия", "Информатика", "Английский язык"]
}

SUBJECT_GRADES = {
    "Математика": list(range(1, 7)), "Алгебра": list(range(7, 12)), "Геометрия": list(range(7, 12)),
    "Вероятность и статистика": list(range(7, 12)), "Русский язык": list(range(1, 12)),
    "Литература": list(range(5, 12)), "Английский язык": list(range(2, 12)),
    "Немецкий язык": list(range(2, 12)), "Физика": list(range(7, 12)), "Химия": list(range(8, 12)),
    "Биология": list(range(5, 12)), "География": list(range(5, 12)), "История": list(range(5, 12)),
    "Обществознание": list(range(6, 12)), "Информатика": list(range(7, 12)), "ОБЗР": list(range(8, 12)),
    "Окружающий мир": list(range(1, 5)), "Технология (труды)": list(range(1, 12)),
    "ИЗО": list(range(1, 9)), "Музыка": list(range(1, 9)), "Физкультура": list(range(1, 12))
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

# --- ФУНКЦИИ РАБОТЫ С ДАННЫМИ ---
def load_user_data():
    items = copy.deepcopy(DEFAULT_ITEMS_DB)
    sched = copy.deepcopy(DEFAULT_SCHEDULE)
    total_score = 0
    active_theme = "default"
    unlocked_themes = ["default"]
    max_lives = 3
    err = None
    
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            items.update(data.get("items_db", {}))
            sched = data.get("schedule", sched)
            total_score = data.get("total_score", 0)
            active_theme = data.get("active_theme", "default")
            unlocked_themes = data.get("unlocked_themes", ["default"])
            max_lives = data.get("max_lives", 3)
        except Exception as e:
            err = f"Ошибка загрузки: {e}"
    return items, sched, total_score, active_theme, unlocked_themes, max_lives, err

def save_user_data():
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "items_db": st.session_state.items_db,
                "schedule": st.session_state.schedule,
                "total_score": st.session_state.total_score,
                "active_theme": st.session_state.active_theme,
                "unlocked_themes": st.session_state.unlocked_themes,
                "max_lives": st.session_state.max_lives
            }, f, ensure_ascii=False, indent=4)
    except Exception as e:
        st.error(f"Не удалось сохранить данные: {e}")

# --- ИНИЦИАЛИЗАЦИЯ СОСТОЯНИЯ ---
if "items_db" not in st.session_state:
    _items, _sched, _score, _active_theme, _unlocked, _max_lives, _err = load_user_data()
    st.session_state.items_db = _items
    st.session_state.schedule = _sched
    st.session_state.total_score = _score
    st.session_state.active_theme = _active_theme
    st.session_state.unlocked_themes = _unlocked
    st.session_state.max_lives = _max_lives
    if _err: st.session_state["load_error"] = _err

if "active_theme" not in st.session_state: st.session_state.active_theme = "default"
if "unlocked_themes" not in st.session_state: st.session_state.unlocked_themes = ["default"]
if "max_lives" not in st.session_state: st.session_state.max_lives = 3
if "total_score" not in st.session_state: st.session_state.total_score = 0

def get_rank(score):
    if score < 100: return "🐣 Новичок"
    if score < 300: return "🎒 Опытный сборщик"
    if score < 600: return "🚀 Мастер рюкзаков"
    return "👑 Гуру расписания"

# --- ПРИМЕНЕНИЕ ТЕМ ОФОРМЛЕНИЯ ---
if st.session_state.active_theme == "space":
    st.markdown("""
    <style>
        .stApp { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); color-scheme: dark; }
        [data-testid="stSidebar"] { background-color: #1a1a2e; }
        .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp label { color: #e0e0e0 !important; }
        [data-testid="stMetricValue"] { color: #ffffff !important; }
        [data-testid="stMetricLabel"] { color: #cccccc !important; }
    </style>
    """, unsafe_allow_html=True)
elif st.session_state.active_theme == "forest":
    st.markdown("""
    <style>
        .stApp { background: linear-gradient(135deg, #d4edda, #c3e6cb); color-scheme: light; }
        [data-testid="stSidebar"] { background-color: #2d6a4f; }
        [data-testid="stSidebar"] p, [data-testid="stSidebar"] h1 { color: #ffffff !important; }
        .stButton>button { background-color: #40916c; color: white; border: none; }
        .stButton>button:hover { background-color: #1b4332; }
    </style>
    """, unsafe_allow_html=True)

# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---
def find_subjects(text: str, grade: int):
    text = text.lower()
    found = []
    for subject, stems in SUBJECT_STEMS.items():
        if subject in st.session_state.items_db and grade in SUBJECT_GRADES.get(subject, []):
            if any(re.search(stem, text) for stem in stems):
                if subject not in found: found.append(subject)
    return found

@st.cache_data(ttl=600, show_spinner=False)
def get_weather(city: str):
    city = city.strip()
    if not city: return "—", "Введите город"
    q = urllib.parse.quote(city)
    try:
        r = requests.get(f"https://wttr.in/{q}?format=%t|%C&lang=ru&m", headers={"User-Agent": "curl/7.68.0"}, timeout=5)
        if r.ok and "|" in r.text and "Unknown" not in r.text:
            t, d = r.text.strip().split("|", 1)
            return t.strip(), d.strip().capitalize()
    except: pass
    try:
        g = requests.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": city, "count": 1, "language": "ru"}, timeout=5).json()
        if g.get("results"):
            lat, lon = g["results"][0]["latitude"], g["results"][0]["longitude"]
            w = requests.get("https://api.open-meteo.com/v1/forecast", params={"latitude": lat, "longitude": lon, "current": "temperature_2m,weather_code"}, timeout=5).json()
            cur = w.get("current", {})
            if cur.get("temperature_2m") is not None:
                return f"{'+' if cur['temperature_2m'] > 0 else ''}{round(cur['temperature_2m'])}°C", WEATHER_CODES.get(cur.get("weather_code"), "Прогноз")
    except: pass
    return "н/д", "Нет данных"

def process_teacher_message(base_lessons, message: str, grade: int):
    lessons = list(base_lessons)
    added_items, logs = [], []
    if not message.strip(): return lessons, added_items, logs
    clauses = [c.strip() for c in re.split(r"[.,;!?\n]+", message.lower()) if c.strip()]
    for clause in clauses:
        m = re.search(r"вместо\s+(.+?)\s+будет\s+(.+)", clause)
        if m:
            for s in find_subjects(m.group(1), grade):
                if s in lessons: lessons.remove(s); logs.append(f"❌ Убран урок **{s}**")
            for s in find_subjects(m.group(2), grade):
                if s not in lessons: lessons.append(s); logs.append(f"➕ Добавлен урок **{s}**")
            continue
        if "не будет" in clause or "отмен" in clause:
            for s in find_subjects(clause, grade):
                if s in lessons: lessons.remove(s); logs.append(f"❌ Убран урок **{s}**")
            continue
        for s in find_subjects(clause, grade):
            if s not in lessons: lessons.append(s); logs.append(f"➕ Добавлен урок **{s}**")
    for keyword, item_name in {"лыж": "Лыжи", "гуаш": "Гуашь", "циркул": "Циркуль", "сменк": "Сменка", "деньг": "Деньги", "зонт": "Зонт"}.items():
        if keyword in message.lower():
            added_items.append((item_name, "Сообщение учителя"))
            logs.append(f"🎒 Добавлена вещь: **{item_name}**")
    return lessons, added_items, logs

# ================= БОКОВАЯ ПАНЕЛЬ =================
with st.sidebar:
    if "load_error" in st.session_state:
        st.warning(st.session_state.pop("load_error"))

    st.header("🎓 Профиль ученика")
    grade = st.selectbox("Параллель (Класс):", options=list(range(1, 12)), index=6)
    class_letter = st.text_input("Буква класса:", value="А").strip()
    
    st.divider()
    st.metric("🏆 Общие очки", st.session_state.total_score)
    st.info(f"**Звание:** {get_rank(st.session_state.total_score)}")

    st.divider()
    st.header("🌤 Погода")
    city = st.text_input("Город:", value="Пермь")
    temp, desc = get_weather(city)
    st.metric(label=city, value=temp)
    st.caption(desc)

st.title("🎒 SmartPack")

# ================= ВКЛАДКИ =================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🎒 Сбор рюкзака", 
    "📅 Расписание", 
    "⚙️ Настройки",
    "🎮 Мини-игра",
    "🛍️ Магазин"
])

# ================= ВКЛАДКА 1 =================
with tab1:
    day = st.radio("📅 Выберите день:", list(st.session_state.schedule.keys()), horizontal=True)
    teacher_msg = st.text_area("Сообщение от учителя (если есть):", placeholder="Вместо алгебры будет химия...")
    final_lessons, extra_items, logs = process_teacher_message(st.session_state.schedule[day], teacher_msg, grade)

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

    desc_l = desc.lower()
    if any(w in desc_l for w in ("дожд", "ливень", "морось")): all_items.append(("Зонт", "Погода"))
    if temp and temp.startswith("-") and int(re.search(r"-?\d+", temp).group()) <= -15:
        all_items.append(("Варежки и шарф", f"Мороз {temp}"))

    st.subheader("✅ Чек-лист")
    if st.button("🔄 Сбросить галочки"):
        for k in list(st.session_state.keys()):
            if k.startswith("chk_"): del st.session_state[k]
        st.rerun()

    checked = 0
    for idx, (item, source) in enumerate(all_items):
        if st.checkbox(f"**{item}** — *{source}*", key=f"chk_{day}_{idx}_{item}"): checked += 1
    st.progress(checked / len(all_items) if all_items else 0.0, text=f"Собрано {checked} из {len(all_items)}")

# ================= ВКЛАДКА 2 (РАСПИСАНИЕ) =================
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
        table_html += f"<td class='lesson-num'>{i+1}</td>"
        for day_name, lessons in st.session_state.schedule.items():
            lesson = lessons[i] if i < len(lessons) else "—"
            cell_class = "today-cell" if (day_name == today_name and lesson != "—") else ("empty-cell" if lesson == "—" else "")
            table_html += f"<td class='{cell_class}'>{lesson}</td>"
        table_html += "</tr>"
    table_html += "</table></div>"
    st.markdown(table_html, unsafe_allow_html=True)

# ================= ВКЛАДКА 3 =================
with tab3:
    st.subheader("⚙️ Настройка расписания")
    edit_day = st.radio("День:", list(st.session_state.schedule.keys()), horizontal=True, key="edit_day")
    allowed = [s for s in st.session_state.items_db.keys() if grade in SUBJECT_GRADES.get(s, [])]
    opts = ["— Нет —"] + allowed
    curr_lessons = st.session_state.schedule[edit_day]
    count = st.number_input("Количество уроков:", min_value=0, max_value=12, value=len(curr_lessons), key=f"c_{edit_day}")
    
    new_sched = []
    for i in range(int(count)):
        d_val = curr_lessons[i] if i < len(curr_lessons) else "— Нет —"
        d_idx = opts.index(d_val) if d_val in opts else 0
        ch = st.selectbox(f"{i+1}-й урок:", options=opts, index=d_idx, key=f"sl_{edit_day}_{i}")
        if ch != "— Нет —": new_sched.append(ch)
        
    if st.button("💾 Сохранить расписание"):
        st.session_state.schedule[edit_day] = new_sched
        save_user_data()
        st.toast("✅ Расписание сохранено!", icon="🎒")

    st.divider()
    st.subheader("🎒 Настройка вещей")
    subj = st.selectbox("Предмет:", options=list(st.session_state.items_db.keys()))
    items_str = st.text_input("Вещи (через запятую):", value=", ".join(st.session_state.items_db[subj]))
    if st.button("✏️ Обновить вещи"):
        st.session_state.items_db[subj] = [x.strip() for x in items_str.split(",") if x.strip()]
        save_user_data()
        st.toast("✅ Вещи обновлены!", icon="📝")

# ================= ВКЛАДКА 4 (ИГРА) =================
with tab4:
    st.subheader("🎮 Тренировка сборки рюкзака")
    
    if "game_lives" not in st.session_state:
        st.session_state.game_lives = st.session_state.max_lives
        st.session_state.game_score = 0
        st.session_state.game_round = 1
        st.session_state.game_items = []
        st.session_state.game_needed = []
        st.session_state.game_collected = []
        st.session_state.game_finished = False

    def start_new_round():
        st.session_state.game_needed = []
        st.session_state.game_collected = []
        available_days = [d for d, lessons in st.session_state.schedule.items() if lessons]
        if not available_days: return
        random_day = random.choice(available_days)
        day_lessons = list(set(st.session_state.schedule[random_day])) # Убираем дубликаты уроков
        
        # ОГРАНИЧЕНИЕ: максимум 4 урока (2 + уровень, но не больше 4)
        num_lessons = min(len(day_lessons), st.session_state.game_round + 1, 4)
        chosen_lessons = random.sample(day_lessons, num_lessons)
        
        for lesson in chosen_lessons:
            items = st.session_state.items_db.get(lesson, ["Тетрадь"])
            st.session_state.game_needed.append(random.choice(items))
            
        # ИСПРАВЛЕНИЕ ОШИБКИ: Убираем дубликаты нужных предметов
        st.session_state.game_needed = list(set(st.session_state.game_needed))
        
        # Собираем все уникальные предметы из базы для дистракторов
        all_possible_items = list(set([item for items in st.session_state.items_db.values() for item in items]))
        distractors = [item for item in all_possible_items if item not in st.session_state.game_needed]
        
        num_distractors = len(st.session_state.game_needed)
        picked_distractors = random.sample(distractors, min(num_distractors, len(distractors)))
        
        # Объединяем и убираем дубликаты на всякий случай
        st.session_state.game_items = list(set(st.session_state.game_needed + picked_distractors))
        random.shuffle(st.session_state.game_items)

    if not st.session_state.game_items and not st.session_state.game_finished:
        start_new_round()

    if not st.session_state.game_finished:
        col1, col2, col3 = st.columns(3)
        col1.metric("❤️ Жизни", f"{st.session_state.game_lives} / {st.session_state.max_lives}")
        col2.metric("⭐ Очки за игру", st.session_state.game_score)
        col3.metric("🔥 Уровень", st.session_state.game_round)
        
        st.info(f"**Задание:** Собери рюкзак. Найди вещи для этих предметов!")
        needed_lessons = []
        for item in st.session_state.game_needed:
            for lesson, items in st.session_state.items_db.items():
                if item in items and lesson not in needed_lessons: needed_lessons.append(lesson)
        st.markdown(" ".join([f"`{l}`" for l in needed_lessons]))
        st.divider()
        
        remaining_items = [i for i in st.session_state.game_items if i not in st.session_state.game_collected]
        cols = st.columns(3)
        
        for idx, item in enumerate(remaining_items):
            col = cols[idx % 3]
            # ИСПРАВЛЕНИЕ ОШИБКИ: добавляем idx в key, чтобы кнопки были уникальными
            if col.button(item, use_container_width=True, key=f"game_btn_{idx}_{item}"):
                if item in st.session_state.game_needed:
                    st.session_state.game_collected.append(item)
                    st.toast(f"✅ Верно! {item} пригодится.", icon="🎒")
                    if len(st.session_state.game_collected) == len(st.session_state.game_needed):
                        st.balloons()
                        earned = 50 * st.session_state.game_round
                        st.session_state.game_score += earned
                        st.session_state.total_score += earned 
                        save_user_data() 
                        st.session_state.game_round += 1
                        st.session_state.game_items = []
                        st.rerun()
                else:
                    st.session_state.game_lives -= 1
                    wrong_subject = "другого класса"
                    for sub, items in st.session_state.items_db.items():
                        if item in items:
                            wrong_subject = sub
                            break
                    st.toast(f"❌ Ой! {item} нужна для '{wrong_subject}', а не для этих уроков.", icon="🚫")
                    
                    if st.session_state.game_lives <= 0: st.session_state.game_finished = True
                    st.rerun()
    else:
        st.error("💀 Игра окончена! Ты потерял все жизни.")
        st.write(f"Твой итоговый счет: **{st.session_state.game_score}** очков.")
        if st.button("🔄 Начать заново", type="primary"):
            st.session_state.game_lives = st.session_state.max_lives
            st.session_state.game_score = 0
            st.session_state.game_round = 1
            st.session_state.game_items = []
            st.session_state.game_finished = False
            st.rerun()

# ================= ВКЛАДКА 5 (МАГАЗИН) =================
with tab5:
    st.subheader("🛍️ Магазин наград")
    st.write(f"У вас на счету: **{st.session_state.total_score}** очков.")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### ❤️ Увеличить запас жизней")
        st.write(f"Увеличивает максимальный запас жизней на 1. Сейчас: **{st.session_state.max_lives}**")
        if st.button("Купить за 50 очков", key="buy_life"):
            if st.session_state.total_score >= 50:
                st.session_state.total_score -= 50
                st.session_state.max_lives += 1
                st.session_state.game_lives = st.session_state.max_lives
                save_user_data()
                st.success("Максимальный запас жизней увеличен!")
                st.rerun()
            else:
                st.error("Недостаточно очков!")

    with col2:
        st.markdown("### 🌌 Тема 'Космос'")
        if "space" not in st.session_state.unlocked_themes:
            if st.button("Купить за 150 очков", key="buy_space"):
                if st.session_state.total_score >= 150:
                    st.session_state.total_score -= 150
                    st.session_state.unlocked_themes.append("space")
                    st.session_state.active_theme = "space"
                    save_user_data(); st.rerun()
                else:
                    st.error("Недостаточно очков!")
        else:
            if st.session_state.active_theme == "space":
                st.success("✅ Активно")
                if st.button("Выключить тему", key="disable_space"):
                    st.session_state.active_theme = "default"
                    save_user_data(); st.rerun()
            else:
                st.info("✅ Куплено")
                if st.button("Включить тему", key="enable_space"):
                    st.session_state.active_theme = "space"
                    save_user_data(); st.rerun()

    st.divider()
    
    col3, col4 = st.columns(2)
    
    with col3:
        st.markdown("### 🌿 Тема 'Лес'")
        if "forest" not in st.session_state.unlocked_themes:
            if st.button("Купить за 150 очков", key="buy_forest"):
                if st.session_state.total_score >= 150:
                    st.session_state.total_score -= 150
                    st.session_state.unlocked_themes.append("forest")
                    st.session_state.active_theme = "forest"
                    save_user_data(); st.rerun()
                else:
                    st.error("Недостаточно очков!")
        else:
            if st.session_state.active_theme == "forest":
                st.success("✅ Активно")
                if st.button("Выключить тему", key="disable_forest"):
                    st.session_state.active_theme = "default"
                    save_user_data(); st.rerun()
            else:
                st.info("✅ Куплено")
                if st.button("Включить тему", key="enable_forest"):
                    st.session_state.active_theme = "forest"
                    save_user_data(); st.rerun()

    with col4:
        st.markdown("### 🎁 Секретный совет")
        st.write("Покупает случайный школьный лайфхак.")
        if st.button("Купить за 10 очков", key="buy_tip"):
            if st.session_state.total_score >= 10:
                st.session_state.total_score -= 10
                save_user_data()
                # ОГРОМНЫЙ СПИСОК СОВЕТОВ
                tips = [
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
                    "Если вы устали, сделайте 5-минутную разминку, а потом возвращайтесь к урокам."
                ]
                st.toast(random.choice(tips), icon="💡")
                st.rerun()
            else:
                st.error("Недостаточно очков!")
