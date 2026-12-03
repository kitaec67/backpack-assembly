import streamlit as st
import streamlit.components.v1 as components
import requests
import json
import os
import re
import copy
import urllib.parse
import datetime
from PIL import Image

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

def load_user_data():
    items = copy.deepcopy(DEFAULT_ITEMS_DB)
    sched = copy.deepcopy(DEFAULT_SCHEDULE)
    err = None
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            items.update(data.get("items_db", {}))
            sched = data.get("schedule", sched)
        except Exception as e:
            err = f"Ошибка загрузки: {e}"
    return items, sched, err

def save_user_data():
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "items_db": st.session_state.items_db,
                "schedule": st.session_state.schedule
            }, f, ensure_ascii=False, indent=4)
    except Exception as e:
        st.error(f"Не удалось сохранить данные: {e}")

if "items_db" not in st.session_state or "schedule" not in st.session_state:
    _items_db, _schedule, _load_err = load_user_data()
    st.session_state.items_db = _items_db
    st.session_state.schedule = _schedule
    if _load_err:
        st.session_state["load_error"] = _load_err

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
                if s in lessons:
                    lessons.remove(s)
                    logs.append(f"❌ Убран урок **{s}** (замена)")
            for s in find_subjects(m.group(2), grade):
                if s not in lessons:
                    lessons.append(s)
                    logs.append(f"➕ Добавлен урок **{s}** (замена)")
            continue
        if "не будет" in clause or "отмен" in clause:
            for s in find_subjects(clause, grade):
                if s in lessons:
                    lessons.remove(s)
                    logs.append(f"❌ Убран урок **{s}** (отмена)")
            continue
        for s in find_subjects(clause, grade):
            if s not in lessons:
                lessons.append(s)
                logs.append(f"➕ Добавлен урок **{s}**")

    for keyword, item_name in {"лыж": "Лыжи", "гуаш": "Гуашь", "циркул": "Циркуль", "сменк": "Сменка", "деньг": "Деньги", "зонт": "Зонт"}.items():
        if keyword in message.lower():
            added_items.append((item_name, "Сообщение учителя"))
            logs.append(f"🎒 Добавлена вещь: **{item_name}**")

    return lessons, added_items, logs

# --- БОКОВАЯ ПАНЕЛЬ ---
with st.sidebar:
    if "load_error" in st.session_state:
        st.warning(st.session_state.pop("load_error"))

    st.header("🎓 Профиль ученика")
    grade = st.selectbox("Параллель (Класс):", options=list(range(1, 12)), index=6)
    class_letter = st.text_input("Буква класса:", value="А").strip()
    st.session_state.user_grade = grade

    st.divider()
    st.header("🌤 Погода")
    city = st.text_input("Город:", value="Пермь")
    temp, desc = get_weather(city)
    st.metric(label=city, value=temp)
    st.caption(desc)

st.title("🎒 SmartPack")

# Делаем 4 вкладки
tab1, tab2, tab3, tab4 = st.tabs([
    "🎒 Сбор рюкзака", 
    "📅 Расписание на неделю", 
    "⚙️ Настройки",
    "🎮 Мини-игра"
])

# ================= ВКЛАДКА 1 =================
with tab1:
    day = st.radio("📅 Выберите день:", list(st.session_state.schedule.keys()), horizontal=True)
    
    st.subheader("🤖 Корректировка по тексту")
    teacher_msg = st.text_area("Вставьте сообщение от учителя (если есть):", placeholder="Вместо алгебры будет химия, принести циркуль.")
    
    final_lessons, extra_items, logs = process_teacher_message(st.session_state.schedule[day], teacher_msg, grade)

    if logs:
        with st.expander("🧠 Лог изменений", expanded=True):
            for log in logs: st.write(log)

    st.info(f"**Уроки на {day.lower()}:** {', '.join(final_lessons) if final_lessons else 'Нет уроков'}")

    all_items, added_names = [], set()
    for lesson in final_lessons:
        for item in st.session_state.items_db.get(lesson, []):
            if item not in added_names:
                all_items.append((item, lesson))
                added_names.add(item)
    for item, source in extra_items:
        if item not in added_names:
            all_items.append((item, source))
            added_names.add(item)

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

# ================= ВКЛАДКА 2 (РАСПИСАНИЕ НА НЕДЕЛЮ) =================
with tab2:
    st.subheader("📅 Ваше расписание на неделю")
    
    days_ru = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
    today_idx = datetime.datetime.now().weekday()
    today_name = days_ru[today_idx] if today_idx < 7 else "Понедельник"

    max_lessons = max([len(l) for l in st.session_state.schedule.values()] + [0])
    
    # Добавляем CSS-стили для таблицы. 
    # color-scheme: light dark - запрещает браузеру телефона насильно инвертировать цвета.
    table_html = """
    <style>
        .schedule-wrapper {
            overflow-x: auto;
            width: 100%;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            -webkit-overflow-scrolling: touch; /* Плавный скролл на iOS */
        }
        .custom-table {
            width: 100%;
            min-width: 600px;
            border-collapse: collapse;
            text-align: center;
            color-scheme: light dark;
        }
        .custom-table th, .custom-table td {
            padding: 12px 8px;
            border: 1px solid var(--secondary-background-color, #ddd);
            color: var(--text-color, #333) !important; /* Принудительно цвет текста из темы */
        }
        .custom-table th {
            background-color: var(--primary-color, #00796b);
            color: #ffffff !important;
            font-weight: bold;
        }
        .custom-table .today-header {
            background-color: #4CAF50;
            color: #ffffff !important;
        }
        .custom-table .lesson-num {
            font-weight: bold;
            background-color: var(--secondary-background-color, #f0f2f6);
        }
        .custom-table .empty-cell {
            color: var(--text-color, #999) !important;
            opacity: 0.5;
        }
        .custom-table .today-cell {
            background-color: rgba(76, 175, 80, 0.15) !important; /* Полупрозрачный зеленый */
            font-weight: bold;
        }
        /* Зебра для строк с уроками (чередование фона) */
        .custom-table tr:nth-child(even) td:not(.today-cell):not(.lesson-num) {
            background-color: var(--background-color, #fff);
        }
        .custom-table tr:nth-child(odd) td:not(.today-cell):not(.lesson-num) {
            background-color: var(--secondary-background-color, #f9f9f9);
        }
    </style>
    <div class="schedule-wrapper">
        <table class="custom-table">
    """
    
    # --- ЗАГОЛОВКИ ---
    table_html += "<tr><th>Урок</th>"
    for day_name in st.session_state.schedule.keys():
        if day_name == today_name:
            table_html += f"<th class='today-header'>🔥 {day_name}</th>"
        else:
            table_html += f"<th>{day_name}</th>"
    table_html += "</tr>"

    # --- ЯЧЕЙКИ С УРОКАМИ ---
    for i in range(max_lessons):
        table_html += "<tr>"
        table_html += f"<td class='lesson-num'>{i+1}</td>"
        
        for day_name, lessons in st.session_state.schedule.items():
            lesson = lessons[i] if i < len(lessons) else "—"
            
            # Определяем класс ячейки
            cell_class = ""
            if day_name == today_name and lesson != "—":
                cell_class = "today-cell"
            elif lesson == "—":
                cell_class = "empty-cell"
            
            table_html += f"<td class='{cell_class}'>{lesson}</td>"
        table_html += "</tr>"
        
    table_html += "</table></div>"
    
    # Выводим нашу красивую таблицу
    st.markdown(table_html, unsafe_allow_html=True)
    
    st.divider()
    total_lessons = sum(len(l) for l in st.session_state.schedule.values())
    st.info(f"📊 **Статистика:** Всего уроков на неделе: **{total_lessons}**")

# ================= ВКЛАДКА 3 =================
with tab3:
    st.subheader("⚙️ Настройка расписания на неделю")
    edit_day = st.radio("Выберите день для редактирования:", list(st.session_state.schedule.keys()), horizontal=True, key="edit_day")
    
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
        st.success("Расписание сохранено!")

    st.divider()
    st.subheader("🎒 Настройка вещей")
    subj = st.selectbox("Предмет:", options=list(st.session_state.items_db.keys()))
    items_str = st.text_input("Вещи (через запятую):", value=", ".join(st.session_state.items_db[subj]))
    if st.button("✏️ Обновить вещи"):
        st.session_state.items_db[subj] = [x.strip() for x in items_str.split(",") if x.strip()]
        save_user_data()
        st.success("Список вещей обновлен!")

# ================= ВКЛАДКА 4 (ИГРА) =================
with tab4:
    st.subheader("🎮 Собери рюкзак (Игра)")
    try:
        # Убедитесь, что файл game.html лежит в одной папке с app.py
        with open("game.html", "r", encoding="utf-8") as f:
            game_html = f.read()
        components.html(game_html, height=800)
    except FileNotFoundError:
        st.error("Файл game.html не найден. Убедитесь, что он лежит в той же папке, что и app.py")
