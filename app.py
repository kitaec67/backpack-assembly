import streamlit as st
import requests
import json
import os
import re
import copy
import urllib.parse
from PIL import Image
from pydantic import BaseModel
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Загружаем API ключ из .env файла
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

st.set_page_config(page_title="SmartPack AI", page_icon="🎒", layout="centered")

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

# Структура ответа от ИИ
class ScheduleSchema(BaseModel):
    lessons: list[str]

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
        return None
    except Exception as e:
        return str(e)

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

# --- НОВАЯ ФУНКЦИЯ ДЛЯ VISION-МОДЕЛИ ---
def analyze_schedule_with_gemini(image_bytes, grade, class_letter):
    if not GEMINI_API_KEY:
        raise Exception("GEMINI_API_KEY не найден. Добавьте его в файл .env")
    
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    # Промпт, который объясняет ИИ, что от него хотят
    prompt = f"""
    На этом фото школьное расписание.
    Найди в таблице колонку (или строку) для {grade}{class_letter} класса (или соответствующий профиль).
    Выпиши названия всех предметов для этого класса в том порядке, в котором они идут сверху вниз (или слева направо).
    Если в названии предмета есть пометки (например, "рус.яз." или "физ-ра"), укажи полное название.
    Верни только список предметов в формате JSON.
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash-001',
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type='image/jpeg'),
                prompt
            ],
            config=types.GenerateContentConfig(
                response_mime_type='application/json',
                response_schema=ScheduleSchema, # Заставляем ИИ вернуть строгий JSON
            ),
        )
        # Парсим JSON и достаем список уроков
        result = json.loads(response.text)
        return result.get("lessons", [])
    except Exception as e:
        raise Exception(f"Ошибка Gemini API: {e}")

def ai_process_schedule(base_lessons, message: str, grade: int):
    lessons = list(base_lessons)
    added_items, ai_logs = [], []
    if not message.strip(): return lessons, added_items, ai_logs

    clauses = [c.strip() for c in re.split(r"[.,;!?\n]+", message.lower()) if c.strip()]

    for clause in clauses:
        m = re.search(r"вместо\s+(.+?)\s+будет\s+(.+)", clause)
        if m:
            for s in find_subjects(m.group(1), grade):
                if s in lessons:
                    lessons.remove(s)
                    ai_logs.append(f"❌ ИИ убрал **{s}** (замена)")
            for s in find_subjects(m.group(2), grade):
                if s not in lessons:
                    lessons.append(s)
                    ai_logs.append(f"➕ ИИ добавил **{s}** (замена)")
            continue
        if "не будет" in clause or "отмен" in clause:
            for s in find_subjects(clause, grade):
                if s in lessons:
                    lessons.remove(s)
                    ai_logs.append(f"❌ ИИ убрал **{s}** (отмена)")
            continue
        for s in find_subjects(clause, grade):
            if s not in lessons:
                lessons.append(s)
                ai_logs.append(f"➕ ИИ добавил **{s}**")

    for keyword, item_name in {"лыж": "Лыжи", "гуаш": "Гуашь", "циркул": "Циркуль", "сменк": "Сменка", "деньг": "Деньги"}.items():
        if keyword in message.lower():
            added_items.append((item_name, "Сообщение учителя"))
            ai_logs.append(f"🎒 ИИ добавил вещь: **{item_name}**")

    return lessons, added_items, ai_logs

with st.sidebar:
    if "load_error" in st.session_state:
        st.warning(st.session_state.pop("load_error"))

    st.header("🎓 Профиль ученика")
    grade = st.selectbox("Параллель (Класс):", options=list(range(1, 12)), index=6)
    class_letter = st.text_input("Буква класса или профиль:", value="А", help="Напишите 'А', 'Б' или 'Технологический'").strip()
    st.session_state.user_grade = grade

    st.divider()
    st.header("🌤 Погода")
    city = st.text_input("Город:", value="Пермь")
    temp, desc = get_weather(city)
    st.metric(label=city, value=temp)
    st.caption(desc)

st.title("🎒 SmartPack AI")

tab1, tab2, tab3 = st.tabs(["🎒 Сбор рюкзака", "📸 Фото расписания", "⚙️ Настроить"])

# ================= ВКЛАДКА 1 =================
with tab1:
    day = st.selectbox("📅 День недели:", list(st.session_state.schedule.keys()))
    teacher_msg = st.text_area("Сообщение от учителя (замены):", placeholder="Вместо алгебры будет химия, принести циркуль.")
    
    final_lessons, extra_items, logs = ai_process_schedule(st.session_state.schedule[day], teacher_msg, grade)

    if logs:
        with st.expander("🧠 Лог ИИ", expanded=True):
            for log in logs: st.write(log)

    st.info(f"**Уроки:** {', '.join(final_lessons) if final_lessons else 'Нет уроков'}")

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

# ================= ВКЛАДКА 2 (Gemini Vision) =================
with tab2:
    st.subheader("📸 Умное распознавание расписания")
    st.info("🤖 ИИ Vision-модель сама найдет вашу колонку в таблице. Просто загрузите общее фото расписания!")

    target_day = st.selectbox("На какой день сохранить?", list(st.session_state.schedule.keys()), key="ocr_day")
    uploaded_file = st.file_uploader("Выберите изображение", type=["jpg", "png", "jpeg"])

    if uploaded_file is not None:
        image = Image.open(uploaded_file)
        st.image(image, caption="Загруженное фото", use_container_width=True)

        if st.button(f"🔍 Найти уроки для {grade}{class_letter}"):
            with st.spinner("Gemini анализирует таблицу и ищет ваш класс..."):
                try:
                    # Конвертируем фото в байты
                    img_rgb = image.convert("RGB")
                    img_rgb.thumbnail((1500, 1500)) # Уменьшаем, чтобы не превысить лимиты API
                    from io import BytesIO
                    buf = BytesIO()
                    img_rgb.save(buf, format="JPEG", quality=85)
                    img_bytes = buf.getvalue()

                    # Отправляем в Gemini
                    found_lessons = analyze_schedule_with_gemini(img_bytes, grade, class_letter)
                    
                    # Дополнительно фильтруем, чтобы отсеять то, чего нет в базе (на случай галлюцинаций ИИ)
                    valid_lessons = []
                    for lesson in found_lessons:
                        matched = find_subjects(lesson, grade)
                        if matched:
                            valid_lessons.extend(matched)
                        else:
                            # Если ИИ нашел предмет, которого нет в базе, можно добавить его как есть, 
                            # но лучше вывести предупреждение
                            st.warning(f"ИИ нашел предмет '{lesson}', но его нет в базе вещей. Он будет пропущен.")
                    
                    # Убираем дубликаты, сохраняя порядок
                    valid_lessons = list(dict.fromkeys(valid_lessons))

                    if valid_lessons:
                        st.session_state.schedule[target_day] = valid_lessons
                        save_user_data()
                        st.success(f"✅ Успешно распознано для {grade}{class_letter}: **{', '.join(valid_lessons)}**")
                    else:
                        st.warning(f"ИИ не смог найти предметы для {grade}{class_letter}. Проверьте, есть ли этот класс на фото.")
                except Exception as e:
                    st.error(f"Ошибка: {e}")

# ================= ВКЛАДКА 3 =================
with tab3:
    st.subheader("⚙️ Ручная настройка")
    edit_day = st.selectbox("День:", list(st.session_state.schedule.keys()), key="edit_day")
    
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
        
    if st.button("💾 Сохранить"):
        st.session_state.schedule[edit_day] = new_sched
        save_user_data()
        st.success("Сохранено!")

    st.divider()
    st.subheader("🎒 Настройка вещей")
    subj = st.selectbox("Предмет:", options=list(st.session_state.items_db.keys()))
    items_str = st.text_input("Вещи (через запятую):", value=", ".join(st.session_state.items_db[subj]))
    if st.button("✏️ Обновить вещи"):
        st.session_state.items_db[subj] = [x.strip() for x in items_str.split(",") if x.strip()]
        save_user_data()
        st.success("Вещи обновлены!")
