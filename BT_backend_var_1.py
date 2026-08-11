from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from typing import List, Optional
import json
import os
import uuid

app = FastAPI()

DATA_FILE = "BT_items.json"
UPLOAD_DIR = "BT_Uploads"

# Создаем папку для фото, если её нет
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Создаем файл базы данных, если его нет
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump([], f, ensure_ascii=False, indent=2)

def load_items() -> List[dict]:
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, IOError):
        # Если файл битый — возвращаем пустой список, а не ломаем сервер
        return []

def save_items(items: List[dict]):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

# --- ГЛАВНАЯ СТРАНИЦА (HTML) ---
@app.get("/")
async def serve_index():
    return FileResponse("BT_frontend_var_1.html")

# --- ПОЛУЧИТЬ СПИСОК ТОВАРОВ (GET /items) ---
@app.get("/items")
def get_items(
    category: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
):
    items = load_items()
    if category:
        items = [i for i in items if i.get("category") == category]
    if min_price is not None:
        items = [i for i in items if i.get("price", 0) >= min_price]
    if max_price is not None:
        items = [i for i in items if i.get("price", 0) <= max_price]
    return items

# --- ДОБАВИТЬ ТОВАР (POST /items) <--- ГЛАВНОЕ ИСПРАВЛЕНИЕ ЗДЕСЬ ---
@app.post("/items")  # Было /add_item, стало /items, чтобы совпадать с фронтендом
async def create_item(  # Имя функции тоже поменяла для ясности
    title: str = Form(...),
    price: float = Form(...),
    category: str = Form(...),
    firm: Optional[str] = Form(None),
    specs: Optional[str] = Form(None),

    # Дефекты
    defect_scratches: str = Form("нет"),
    defect_abrasions: str = Form("нет"),
    defect_cracks: str = Form("нет"),
    condition: str = Form("рабочее"),

    photo: Optional[UploadFile] = File(None),
):
    items = load_items()
    photo_path = None
    unique_name = None

    # Обработка фото
    if photo:
        ext = os.path.splitext(photo.filename)[1].lower()
        if ext not in [".jpg", ".jpeg", ".png", ".webp"]:
            raise HTTPException(status_code=400, detail="Только JPG/PNG/WEBP")
        
        unique_name = f"{uuid.uuid4().hex}{ext}"
        photo_path = os.path.join(UPLOAD_DIR, unique_name)
        
        with open(photo_path, "wb") as buffer:
            buffer.write(await photo.read())

    new_item = {
        "id": str(uuid.uuid4()),
        "title": title,
        "price": price,
        "category": category,
        "firm": firm,
        "specs": specs,
        "defect_scratches": defect_scratches,
        "defect_abrasions": defect_abrasions,
        "defect_cracks": defect_cracks,
        "condition": condition,
        # Ссылка на фото: /static/имя_файла
        "photo": f"/static/{unique_name}" if photo_path else None,
    }

    items.append(new_item)
    save_items(items)
    
    return new_item

# Раздаём загруженные фото
app.mount("/static", StaticFiles(directory=UPLOAD_DIR), name="static")

# CORS (разрешаем все запросы, чтобы фронтенд мог общаться с бэкендом)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
