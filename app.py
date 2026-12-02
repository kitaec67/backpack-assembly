import streamlit as st
import requests
import io
import json
import os
import re
import copy
import urllib.parse
from PIL import Image

st.set_page_config(page_title="SmartPack AI", page_icon="🎒", layout="centered")

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_data.json")

# Добавлены Математика и Окружающий мир для младших классов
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

# С какого по какой класс преподается предмет
SUBJECT_GRADES = {
    "Математика": [1, 2, 3, 4, 5, 6],
    "Алгебра": [7, 8, 9, 10, 11],
    "Геометрия": [7, 8, 9, 10, 11],
    "Вероятность и статистика": [7, 8, 9, 10, 11],
    "Русский язык": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
    "Литература": [5, 6, 7, 8, 9, 10, 11],
    "Английский язык": [2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
    "Немецкий язык": [2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
    "Физика": [7, 8, 9, 10, 11],
    "Химия": [8, 9, 10, 11],
    "Биология": [5, 6, 7, 8, 9, 10, 11],
    "География": [5, 6, 7, 8, 9, 10, 11],
    "История": [5, 6, 7, 8, 9, 10, 11],
    "Обществознание": [6, 7, 8, 9, 10, 11],
    "Информатика": [7, 8, 9, 10, 11],
    "ОБЗР": [8, 9, 10, 11],
    "Окружающий мир": [1, 2, 3, 4],
    "Технология (труды)": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
    "ИЗО": [1, 2, 3, 4, 5, 6, 7, 8],
    "Музыка": [1, 2, 3, 4, 5, 6, 7, 8],
    "Физкультура": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
}

EXTRA_ITEMS_KEYWORDS = {
    "лыж": "Лыжи и ботинки",
    "гуаш": "Краски гуашь",
    "циркул": "Циркуль",
    "атлас": "Атлас и контурные карты",
    "сменк": "Сменная обувь",
    "справк": "Медицинская справка",
    "деньг": "Деньги на обед / экскурсию",
    "денег": "Деньги на обед / экскурсию",
    "зонт": "Зонт",
}

SUBJECT_STEMS = {
    "Математика": [r"\bматематик"],
    "Алгебра": [r"\bалгебр"],
    "Геометрия": [r"\bгеометр"],
    "Вероятность и статистика": [r"\bвероятн", r"\bстатистик"],
    "Русский язык": [r"\bрусск"],
    "Литература": [r"\bлитератур"],
    "Английский язык": [r"\bангл"],
    "Немецкий язык": [r"\bнемец"],
    "Физика": [r"\bфизик"],
    "Химия": [r"\bхими"],
    "Биология": [r"\bбиолог"],
    "География": [r"\bгеограф"],
    "История": [r"\bистори"],
    "Обществознание": [r"\bобществ"],
    "Информатика": [r"\bинформат"],
    "ОБЗР": [r"\bобзр"],
    "Окружающий мир": [r"\bокружающ"],
    "Технология (труды)": [r"\bтехнолог", r"\bтруд"],
    "ИЗО": [r"\bизо\b"],
    "Музыка": [r"\bмузык"],
    "Физкультура": [r"\bфизкультур", r"\bфиз-?ра"],
}

WEATHER_CODES = {
    0: "Ясно", 1: "Малооблачно", 2: "Облачно", 3: "Пасмурно",
    45: "Туман", 48: "Иней",
    51: "Слабая морось", 53: "Морось", 55: "Сильная морось",
    61: "Слабый дождь", 63: "Дождь", 65: "Сильный дождь",
    71: "Слабый снег", 73: "Снег", 75: "Сильный снег",
    77: "Снежные зёрна",
    80: "Слабый ливень", 81: "Ливень", 82: "Сильный ливень",
    85: "Снегопад", 86: "Сильный снегопад",
    95: "Гроза", 96: "Гроза с градом", 99: "Сильная гроза с градом",
}

# --- РАБОТА С ДАННЫМИ ---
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
            err = f"Не удалось загрузить сохранённые данные: {e}. Используются значения по умолчанию."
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
    """Ищет упомянутые предметы, но только те, что доступны для указанного класса."""
    text = text.lower()
    found = []
    for subject, stems in SUBJECT_STEMS.items():
        if subject in st.session_state.items_db and grade in SUBJECT_GRADES.get(subject, []):
            if any(re.search(stem, text) for stem in stems):
                found.append(subject)
    return found


# --- ПОГОДА ---
@st.cache_data(ttl=600, show_spinner=False)
def get_weather(city: str):
    city = city.strip()
    if not city:
        return "—", "Введите город"

    q = urllib.parse.quote(city)

    try:
        r = requests.get(
            f"https://wttr.in/{q}?format=%t|%C&lang=ru&m",
            headers={"User-Agent": "curl/7.68.0"},
            timeout=5,
        )
        if r.ok and "|" in r.text and "Unknown" not in r.text:
            t, d = r.text.strip().split("|", 1)
            t, d = t.strip(), d.strip().capitalize()
            if t and d:
                return t, d
    except requests.RequestException:
        pass

    try:
        g = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "ru"},
            timeout=5,
        ).json()
        if g.get("results"):
            lat = g["results"][0]["latitude"]
            lon = g["results"][0]["longitude"]
            w = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat, "longitude": lon,
                    "current": "temperature_2m,weather_code",
                },
                timeout=5,
            ).json()
            cur = w.get("current", {})
            t = cur.get("temperature_2m")
            code = cur.get("weather_code")
            if t is not None:
                sign = "+" if t > 0 else ""
                return f"{sign}{round(t)}°C", WEATHER_CODES.get(code, "Прогноз Open-Meteo")
    except (requests.RequestException, KeyError, ValueError):
        pass

    return "н/д", "Погода недоступна"


# --- OCR ---
def recognize_text_cloud(image_bytes):
    url = "https://api.ocr.space/parse/image"
    payload = {
        "apikey": "helloworld",
        "language": "rus",
        "isOverlayRequired": False,
        "OCREngine": 2,
    }
    files = {"file": ("schedule.jpg", image_bytes, "image/jpeg")}
    response = requests.post(url, data=payload, files=files, timeout=20)
    result = response.json()
    if result.get("IsErroredOnProcessing"):
        err = result.get("ErrorMessage", ["Ошибка распознавания"])
        if isinstance(err, list):
            err = err[0] if err else "Ошибка распознавания"
        raise Exception(err)
    parsed = result.get("ParsedResults", [])
    if parsed:
        return parsed[0].get("ParsedText", "")
    return ""


# --- РАЗБОР СООБЩЕНИЯ УЧИТЕЛЯ ---
def ai_process_schedule(base_lessons, message: str, grade: int):
    lessons = list(base_lessons)
    added_items = []
    ai_logs = []
    if not message.strip():
        return lessons, added_items, ai_logs

    clauses = [c.strip() for c in re.split(r"[.,;!?\n]+", message.lower()) if c.strip()]

    for clause in clauses:
        m = re.search(r"вместо\s+(.+?)\s+будет\s+(.+)", clause)
        if m:
            for s in find_subjects(m.group(1), grade):
                if s in lessons:
                    lessons.remove(s)
                    ai_logs.append(f"❌ ИИ убрал урок **{s}** (замена)")
            for s in find_subjects(m.group(2), grade):
                if s not in lessons:
                    lessons.append(s)
                    ai_logs.append(f"➕ ИИ добавил урок **{s}** (замена)")
            continue

        if "не будет" in clause or "отмен" in clause:
            for s in find_subjects(clause, grade):
                if s in lessons:
                    lessons.remove(s)
                    ai_logs.append(f"❌ ИИ убрал урок **{s}** (отмена)")
            continue

        for s in find_subjects(clause, grade):
            if s not in lessons:
                lessons.append(s)
                ai_logs.append(f"➕ ИИ добавил урок **{s}**")

    msg = message.lower()
    known_names = [name for name, _ in added_items]
    for keyword, item_name in EXTRA_ITEMS_KEYWORDS.items():
        if keyword in msg and item_name not in known_names:
            added_items.append((item_name, "По сообщению учителя"))
            known_names.append(item_name)
            ai_logs.append(f"🎒 ИИ добавил вещь: **{item_name}**")

    return lessons, added_items, ai_logs


# --- БОКОВАЯ ПАНЕЛЬ ---
with st.sidebar:
    if "load_error" in st.session_state:
        st.warning(st.session_state.pop("load_error"))

    # НОВОЕ: Выбор класса
    st.header("🎓 Профиль ученика")
    grade = st.selectbox(
        "В каком вы классе?", 
        options=list(range(1, 12)), 
        index=6, # По умолчанию 7 класс
        help="От этого зависит, какие предметы появятся в расписании."
    )
    st.session_state.user_grade = grade

    st.divider()

    st.header("🌤 Погодный модуль")
    city = st.text_input("Введите ваш город:", value="Пермь")
    temp, desc = get_weather(city)
    st.metric(label=f"Погода: {city}", value=temp)
    st.caption(desc)

# --- ОСНОВНОЙ ЭКРАН ---
st.title("🎒 SmartPack AI")

tab1, tab2, tab3 = st.tabs([
    "🎒 Сбор рюкзака",
    "📸 Фото расписания (ИИ)",
    "⚙️ Настроить расписание",
])

# ================= ВКЛАДКА 1 =================
with tab1:
    day = st.selectbox("📅 Выберите день недели:", list(st.session_state.schedule.keys()))

    st.subheader("🤖 ИИ-корректировка по сообщению учителя")
    teacher_msg = st.text_area(
        "Вставьте текст из школьного чата (если есть замены или доп. задания):",
        placeholder="Пример: Завтра вместо алгебры будет химия, принести циркуль и сменку!",
    )

    final_lessons, extra_items, logs = ai_process_schedule(
        st.session_state.schedule[day], teacher_msg, st.session_state.user_grade
    )

    if logs:
        with st.expander("🧠 Лог работы ИИ-ассистента", expanded=True):
            for log in logs:
                st.write(log)

    if final_lessons:
        numbered = [f"{i+1}. {subj}" for i, subj in enumerate(final_lessons)]
        st.info(f"**Уроки на {day.lower()}:** {', '.join(numbered)}")
    else:
        st.info(f"**Уроки на {day.lower()}:** Уроков нет")

    all_items = []
    added_names = set()
    for lesson in final_lessons:
        for item_name in st.session_state.items_db.get(lesson, []):
            if item_name not in added_names:
                all_items.append((item_name, lesson))
                added_names.add(item_name)
    for item_name, source in extra_items:
        if item_name not in added_names:
            all_items.append((item_name, source))
            added_names.add(item_name)

    desc_l = desc.lower()
    if any(w in desc_l for w in ("дожд", "ливень", "морось", "гроза")):
        all_items.append(("Зонт", "Погода: осадки"))
    if temp and temp.strip().startswith("-"):
        m_t = re.search(r"-?\d+", temp)
        if m_t and int(m_t.group()) <= -15:
            all_items.append(("Тёплые варежки и шарф", f"Погода: {temp}"))

    st.subheader("✅ Чек-лист вещей")

    if st.button("🔄 Сбросить все галочки"):
        for k in list(st.session_state.keys()):
            if k.startswith("chk_"):
                del st.session_state[k]
        st.rerun()

    checked_count = 0
    for idx, (item_name, source) in enumerate(all_items):
        if st.checkbox(
            f"**{item_name}** — *{source}*",
            key=f"chk_{day}_{idx}_{item_name}",
        ):
            checked_count += 1

    st.divider()
    progress = checked_count / len(all_items) if all_items else 0.0
    st.progress(
        progress,
        text=f"Собрано: {int(progress * 100)}% ({checked_count} из {len(all_items)})",
    )

# ================= ВКЛАДКА 2 =================
with tab2:
    st.subheader("📸 Загрузите фото дневника или скриншот журнала")

    target_day = st.selectbox(
        "На какой день сохранить распознанное расписание?",
        list(st.session_state.schedule.keys()),
        key="ocr_day",
    )
    uploaded_file = st.file_uploader(
        "Выберите изображение (JPG, PNG)", type=["jpg", "jpeg", "png"]
    )

    if uploaded_file is not None:
        image = Image.open(uploaded_file)
        st.image(image, caption="Загруженное расписание", use_container_width=True)

        if st.button("🔍 Распознать уроки через ИИ"):
            with st.spinner("ИИ считывает текст с фотографии..."):
                try:
                    img_rgb = image.convert("RGB")
                    img_rgb.thumbnail((1200, 1200))
                    buf = io.BytesIO()
                    img_rgb.save(buf, format="JPEG", quality=85)

                    recognized_text = recognize_text_cloud(buf.getvalue())
                    st.write("**Распознанный текст с фото:**")
                    st.code(recognized_text or "— пусто —")

                    # Ищем только предметы для текущего класса
                    found_lessons = find_subjects(recognized_text, st.session_state.user_grade)

                    if found_lessons:
                        st.session_state.schedule[target_day] = found_lessons
                        err = save_user_data()
                        if err:
                            st.warning(f"Найдено, но не сохранено на диск: {err}")
                        st.success(
                            f"✅ Найдены уроки для {st.session_state.user_grade} класса: **{', '.join(found_lessons)}**. "
                            f"Расписание на **{target_day.lower()}** сохранено! "
                            f"Перейдите во вкладку «Сбор рюкзака»."
                        )
                    else:
                        st.warning(
                            f"Не удалось сопоставить текст с предметами для {st.session_state.user_grade} класса. "
                            "Попробуйте более чёткое фото, смените класс в боковой панели или настройте вручную."
                        )
                except Exception as e:
                    st.error(f"Ошибка при работе OCR: {e}")

# ================= ВКЛАДКА 3 =================
with tab3:
    st.subheader("⚙️ Настройка расписания")
    edit_day = st.selectbox(
        "Выберите день для редактирования:",
        list(st.session_state.schedule.keys()),
        key="edit_day",
    )

    current_lessons = st.session_state.schedule[edit_day]
    default_count = len(current_lessons)

    lessons_count = st.number_input(
        f"Количество уроков ({edit_day.lower()}):",
        min_value=0,
        max_value=12,
        value=default_count,
        step=1,
        key=f"count_{edit_day}",
    )

    # Доступные предметы только для текущего класса
    allowed_subjects = [
        subj for subj in st.session_state.items_db.keys() 
        if st.session_state.user_grade in SUBJECT_GRADES.get(subj, [])
    ]
    options_list = ["— Не выбран —"] + allowed_subjects

    new_day_schedule = []
    for i in range(int(lessons_count)):
        default_val = current_lessons[i] if i < len(current_lessons) else "— Не выбран —"
        # Если сохраненный предмет не подходит для текущего класса, сбрасываем на "Не выбран"
        default_idx = options_list.index(default_val) if default_val in options_list else 0
        
        chosen = st.selectbox(
            f"{i + 1}-й урок:",
            options=options_list,
            index=default_idx,
            key=f"slot_{edit_day}_{i}",
        )
        if chosen != "— Не выбран —":
            new_day_schedule.append(chosen)

    if st.button("💾 Сохранить расписание на этот день"):
        st.session_state.schedule[edit_day] = new_day_schedule
        err = save_user_data()
        if err:
            st.error(f"Не удалось сохранить: {err}")
        else:
            st.success(
                f"Расписание на {edit_day.lower()} сохранено! "
                f"Уроков: {len(new_day_schedule)}"
            )

    st.divider()
    st.subheader("🎒 Настройка вещей для предметов")

    subj_to_edit = st.selectbox(
        "Выберите предмет, чтобы изменить список вещей:",
        options=list(st.session_state.items_db.keys()),
        key="edit_items_subj",
    )

    current_items_str = ", ".join(st.session_state.items_db[subj_to_edit])
    updated_items_str = st.text_input(
        f"Вещи для предмета «{subj_to_edit}» (через запятую):",
        value=current_items_str,
        key=f"items_input_{subj_to_edit}",
    )

    if st.button("✏️ Обновить вещи для этого предмета"):
        cleaned_items = [x.strip() for x in updated_items_str.split(",") if x.strip()]
        if cleaned_items:
            st.session_state.items_db[subj_to_edit] = cleaned_items
            err = save_user_data()
            if err:
                st.error(f"Не удалось сохранить: {err}")
            else:
                st.success(f"Список вещей для «{subj_to_edit}» обновлён и сохранён!")
        else:
            st.warning("Список не может быть пустым. Введите хотя бы один предмет.")

    st.divider()
    st.subheader("➕ Добавить свой новый предмет в базу")
    new_subj = st.text_input("Название нового предмета (например: Астрономия):")
    new_items = st.text_input(
        "Нужные вещи через запятую (например: Учебник, Тетрадь, Звёздная карта):"
    )
    if st.button("Добавить предмет"):
        if new_subj and new_items:
            subj_name = new_subj.strip()
            st.session_state.items_db[subj_name] = [
                x.strip() for x in new_items.split(",") if x.strip()
            ]
            
            # Привязываем новый предмет к текущему классу
            SUBJECT_GRADES.setdefault(subj_name, [st.session_state.user_grade])
            SUBJECT_STEMS.setdefault(
                subj_name,
                [r"\b" + re.escape(subj_name.lower()[:5])],
            )
            
            err = save_user_data()
            if err:
                st.error(f"Не удалось сохранить: {err}")
            else:
                st.success(
                    f"Предмет «{subj_name}» добавлен для {st.session_state.user_grade} класса. "
                    f"Теперь его можно выбрать в расписании."
                )
        else:
            st.warning("Введите и название предмета, и список вещей.")
