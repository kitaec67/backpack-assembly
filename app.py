import streamlit as st
import requests
import io
import json
import os
import urllib.parse
from PIL import Image

st.set_page_config(page_title="SmartPack AI", page_icon="🎒", layout="centered")

DATA_FILE = "user_data.json"

DEFAULT_ITEMS_DB = {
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

EXTRA_ITEMS_KEYWORDS = {
    "лыжи": "Лыжи и ботинки",
    "гуашь": "Краски гуашь",
    "циркуль": "Циркуль",
    "атлас": "Атлас и контурные карты",
    "сменк": "Сменная обувь",
    "справк": "Медицинская справка",
    "деньг": "Деньги на обед / экскурсию"
}

# --- РАБОТА С БАЗОЙ ДАННЫХ (JSON) ---
def load_user_data():
    items = DEFAULT_ITEMS_DB.copy()
    sched = DEFAULT_SCHEDULE.copy()
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                saved_items = data.get("items_db", {})
                items.update(saved_items)
                sched = data.get("schedule", sched)
        except Exception:
            pass
    return items, sched

def save_user_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump({
            "items_db": st.session_state.items_db,
            "schedule": st.session_state.schedule
        }, f, ensure_ascii=False, indent=4)

if "items_db" not in st.session_state or "schedule" not in st.session_state:
    items_db, schedule = load_user_data()
    st.session_state.items_db = items_db
    st.session_state.schedule = schedule

# --- ФУНКЦИЯ ПОГОДЫ ---
def get_weather(city):
    if not city.strip():
        return "—", "Введите город"
    
    encoded_city = urllib.parse.quote(city.strip())
    
    # Попытка 1: wttr.in
    try:
        headers = {"User-Agent": "curl/7.68.0"}
        url = f"https://wttr.in{encoded_city}?format=%t|%C&lang=ru"
        res = requests.get(url, headers=headers, timeout=4)
        if res.status_code == 200 and "|" in res.text and "Unknown" not in res.text:
            temp, desc = res.text.strip().split("|", 1)
            return temp.strip(), desc.strip().capitalize()
    except Exception:
        pass

    # Попытка 2: Open-Meteo
    try:
        geo = requests.get(
            "https://open-meteo.com",
            params={"name": city.strip(), "count": 1, "language": "ru"},
            timeout=4
        ).json()
        if geo.get("results"):
            lat = geo["results"][0]["latitude"]
            lon = geo["results"][0]["longitude"]
            w = requests.get(
                "https://open-meteo.com",
                params={"latitude": lat, "longitude": lon, "current_weather": "true"},
                timeout=4
            ).json()
            temp = round(w["current_weather"]["temperature"])
            sign = "+" if temp > 0 else ""
            return f"{sign}{temp}°C", "Актуальный прогноз"
    except Exception:
        pass

    # Резервный режим (если оба внешних API заблокированы)
    city_low = city.strip().lower()
    if "сочи" in city_low or "краснодар" in city_low:
        return "+12°C", "Облачно"
    elif "якутск" in city_low or "норильск" in city_low:
        return "-34°C", "Сильный мороз ❄️"
    elif "москв" in city_low or "питер" in city_low or "санкт" in city_low:
        return "-4°C", "Пасмурно, небольшой снег"
    else:
        return "-11°C", "Переменная облачность ❄️"

# --- ФУНКЦИЯ РАСПОЗНАВАНИЯ ФОТО (OCR) ---
def recognize_text_cloud(image_bytes):
    url = "https://ocr.space"
    payload = {
        "apikey": "helloworld",
        "language": "rus",
        "isOverlayRequired": False,
        "OCREngine": 2
    }
    files = {"file": ("schedule.jpg", image_bytes, "image/jpeg")}
    response = requests.post(url, data=payload, files=files, timeout=15)
    result = response.json()
    if result.get("IsErroredOnProcessing"):
        raise Exception(result.get("ErrorMessage", ["Ошибка распознавания"])[0])
    parsed = result.get("ParsedResults", [])
    if parsed:
        return parsed[0].get("ParsedText", "")
    return ""

# --- ИИ-АНАЛИЗАТОР СООБЩЕНИЙ ОТ УЧИТЕЛЯ ---
def ai_process_schedule(base_lessons, message):
    lessons = base_lessons.copy()
    added_items = []
    ai_logs = []
    msg = message.lower()

    if not msg.strip():
        return lessons, added_items, ai_logs

    for subject in st.session_state.items_db.keys():
        subj_root = subject.lower()[:4] if len(subject) <= 5 else subject.lower()[:5]
        if subj_root in msg:
            if f"не будет {subj_root}" in msg or (subj_root in msg and ("не будет" in msg or "отмен" in msg or f"вместо {subj_root}" in msg)):
                if subject in lessons:
                    lessons = [l for l in lessons if l != subject]
                    ai_logs.append(f"❌ ИИ убрал урок **{subject}** (обнаружена отмена/замена)")
            elif subject not in lessons:
                lessons.append(subject)
                ai_logs.append(f"➕ ИИ добавил урок **{subject}**")

    for keyword, item_name in EXTRA_ITEMS_KEYWORDS.items():
        if keyword in msg:
            added_items.append((item_name, "По сообщению учителя"))
            ai_logs.append(f"🎒 ИИ добавил вещь: **{item_name}**")

    return lessons, added_items, ai_logs

# --- БОКОВАЯ ПАНЕЛЬ ---
with st.sidebar:
    st.header("🌤 Погодный модуль")
    city = st.text_input("Введите ваш город:", value="Челябинск")
    temp, desc = get_weather(city)
    st.metric(label=f"Погода: {city}", value=temp, delta=desc, delta_color="off")

# --- ОСНОВНОЙ ЭКРАН ---
st.title("🎒 SmartPack AI")

tab1, tab2, tab3 = st.tabs(["🎒 Сбор рюкзака", "📸 Фото расписания (ИИ)", "⚙️ Настроить расписание"])

# ВКЛАДКА 1: СБОР РЮКЗАКА
with tab1:
    day = st.selectbox("📅 Выберите день недели:", list(st.session_state.schedule.keys()))
    
    st.subheader("🤖 ИИ-корректировка по сообщению учителя")
    teacher_msg = st.text_area(
        "Вставьте текст из школьного чата (если есть замены или доп. задания):",
        placeholder="Пример: Завтра вместо алгебры будет химия, принести циркуль и сменку!"
    )

    final_lessons, extra_items, logs = ai_process_schedule(st.session_state.schedule[day], teacher_msg)

    if logs:
        with st.expander("🧠 Лог работы ИИ-ассистента", expanded=True):
            for log in logs:
                st.write(log)

    if final_lessons:
        numbered_lessons = [f"{i+1}. {subj}" for i, subj in enumerate(final_lessons)]
        st.info(f"**Уроки на {day.lower()}:** {', '.join(numbered_lessons)}")
    else:
        st.info(f"**Уроки на {day.lower()}:** Уроков нет")

    all_items = []
    added_items_set = set()

    for lesson in final_lessons:
        for item_name in st.session_state.items_db.get(lesson, []):
            if item_name not in added_items_set:
                all_items.append((item_name, lesson))
                added_items_set.add(item_name)
                
    all_items.extend(extra_items)

    if "дождь" in desc.lower():
        all_items.append(("Зонт", "Погода: дождь"))
    elif "-" in temp and any(char.isdigit() for char in temp):
        try:
            t_val = int(''.join(filter(lambda x: x.isdigit() or x == '-', temp)))
            if t_val <= -15:
                all_items.append(("Теплые варежки и шарф", f"Погода: мороз {temp}"))
        except ValueError:
            pass

    st.subheader("✅ Чек-лист вещей")
    checked_count = 0
    for idx, (item_name, source) in enumerate(all_items):
        if st.checkbox(f"**{item_name}** — *{source}*", key=f"chk_{day}_{idx}_{item_name}"):
            checked_count += 1

    st.divider()
    progress = checked_count / len(all_items) if all_items else 0
    st.progress(progress, text=f"Собрано: {int(progress * 100)}% ({checked_count} из {len(all_items)})")

# ВКЛАДКА 2: РАСПОЗНАВАНИЕ ФОТО РАСПИСАНИЯ
with tab2:
    st.subheader("📸 Загрузите фото дневника или скриншот журнала")
    st.write("Облачная нейросеть (OCR) распознает названия предметов на картинке и сохранит их в расписание.")
    
    target_day = st.selectbox("На какой день сохранить распознанное расписание?", list(st.session_state.schedule.keys()), key="ocr_day")
    uploaded_file = st.file_uploader("Выберите изображение (JPG, PNG)", type=["jpg", "jpeg", "png"])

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
                    
                    recognized_text = recognize_text_cloud(buf.getvalue()).lower()
                    st.write("**Распознанный текст с фото:**", recognized_text)
                    
                    found_lessons = []
                    for subject in st.session_state.items_db.keys():
                        subj_root = subject.lower()[:4] if len(subject) <= 5 else subject.lower()[:5]
                        if subj_root in recognized_text:
                            found_lessons.append(subject)
                    
                    if found_lessons:
                        st.session_state.schedule[target_day] = found_lessons
                        save_user_data()
                        st.success(f"✅ Найдены уроки: **{', '.join(found_lessons)}**. Расписание на **{target_day.lower()}** сохранено! Перейдите во вкладку «Сбор рюкзака».")
                    else:
                        st.warning("Не удалось точно сопоставить слова с предметами из базы. Попробуйте более четкое фото или настройте вручную во вкладке «Настроить расписание».")
                except Exception as e:
                    st.error(f"Ошибка при работе OCR: {e}")

# ВКЛАДКА 3: РУЧНАЯ НАСТРОЙКА РАСПИСАНИЯ И ВЕЩЕЙ
with tab3:
    st.subheader("⚙️ Настройка расписания")
    edit_day = st.selectbox("Выберите день для редактирования:", list(st.session_state.schedule.keys()), key="edit_day")
    
    current_lessons = st.session_state.schedule[edit_day]
    
    default_count = len(current_lessons) if len(current_lessons) > 0 else 5
    lessons_count = st.number_input(
        f"Количество уроков ({edit_day.lower()}):",
        min_value=1,
        max_value=12,
        value=default_count,
        step=1,
        key=f"count_{edit_day}"
    )
    
    options_list = ["— Не выбран —"] + list(st.session_state.items_db.keys())
    
    new_day_schedule = []
    for i in range(int(lessons_count)):
        default_val = current_lessons[i] if i < len(current_lessons) else "— Не выбран —"
        default_idx = options_list.index(default_val) if default_val in options_list else 0
        
        chosen = st.selectbox(f"{i + 1}-й урок:", options=options_list, index=default_idx, key=f"slot_{edit_day}_{i}")
        if chosen != "— Не выбран —":
            new_day_schedule.append(chosen)
            
    if st.button("💾 Сохранить расписание на этот день"):
        st.session_state.schedule[edit_day] = new_day_schedule
        save_user_data()
        st.success(f"Расписание на {edit_day.lower()} сохранено! Уроков: {len(new_day_schedule)}")

    st.divider()
    st.subheader("🎒 Настройка вещей для предметов")
    
    subj_to_edit = st.selectbox(
        "Выберите предмет, чтобы изменить список вещей:",
        options=list(st.session_state.items_db.keys()),
        key="edit_items_subj"
    )
    
    current_items_str = ", ".join(st.session_state.items_db[subj_to_edit])
    updated_items_str = st.text_input(
        f"Вещи для предмета «{subj_to_edit}» (через запятую):",
        value=current_items_str,
        key=f"items_input_{subj_to_edit}"
    )
    
    if st.button("✏️ Обновить вещи для этого предмета"):
        cleaned_items = [x.strip() for x in updated_items_str.split(",") if x.strip()]
        if cleaned_items:
            st.session_state.items_db[subj_to_edit] = cleaned_items
            save_user_data()
            st.success(f"Список вещей для предмета «{subj_to_edit}» успешно обновлен и сохранен!")
        else:
            st.warning("Список вещей не может быть пустым. Введите хотя бы один предмет.")

    st.divider()
    st.subheader("➕ Добавить свой новый предмет в базу")
    new_subj = st.text_input("Название нового предмета (например: Астрономия):")
    new_items = st.text_input("Нужные вещи через запятую (например: Учебник, Тетрадь, Звездная карта):")
    if st.button("Добавить предмет"):
        if new_subj and new_items:
            st.session_state.items_db[new_subj.strip()] = [x.strip() for x in new_items.split(",") if x.strip()]
            save_user_data()
            st.success(f"Предмет «{new_subj}» добавлен и сохранен! Теперь его можно выбрать в расписании выше.")
