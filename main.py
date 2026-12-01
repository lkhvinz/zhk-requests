import sqlite3
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Literal
import bcrypt
from datetime import datetime, timedelta, timezone
import jwt
from config import SECRET_KEY
from fastapi.staticfiles import StaticFiles
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
security = HTTPBearer()

class UserIn(BaseModel):
    username: str = Field(min_length=3)
    password: str = Field(min_length=6)

class StatusIn(BaseModel):
    status: Literal["новая", "в работе", "выполнена"]

class RequestIn(BaseModel):
    full_name: str = Field(min_length=1)
    apartment: str = Field(min_length=1)
    phone: str = Field(min_length=10)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Недействительный токен")

    return {"username": payload["sub"], "role": payload["role"], "id": payload["id"]}


@app.get("/")
def home():
    return {"message": "Сервер работает"}


@app.post("/requests")
def create_request(data: RequestIn, current_user: dict = Depends(get_current_user)):
    conn = sqlite3.connect("requests.db")
    cur = conn.cursor()
    cur.execute("INSERT INTO requests (full_name, apartment, phone, user_id) VALUES (?, ?, ?, ?)", (data.full_name, data.apartment, data.phone, current_user["id"]))
    conn.commit()
    new_id = cur.lastrowid
    item = {"id": new_id, **data.model_dump(), "user_id": current_user["id"]}
    conn.close()
    return item


@app.get("/requests")
def list_requests(current_user: dict = Depends(get_current_user)):
    conn = sqlite3.connect("requests.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    if current_user["role"] == "admin":
        cur.execute("SELECT * FROM requests")
    else:
        cur.execute("SELECT * FROM requests WHERE user_id = ?", (current_user["id"],))
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.patch("/requests/{request_id}/status")
def change_status(request_id: int, data: StatusIn, current_user: dict = Depends(get_current_user)):

    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    
    conn = sqlite3.connect("requests.db")
    cur = conn.cursor()
    cur.execute("UPDATE requests SET status = ? WHERE id = ?", (data.status, request_id))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    return {"id": request_id, "status": data.status}

@app.post("/register")
def register(data: UserIn):
    hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    conn = sqlite3.connect("requests.db")
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO users(username, password_hash) VALUES (?,?)", (data.username, hashed))
        conn.commit()
        new_id = cur.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="логин уже занят")
    finally:
        conn.close()
    return { "id": new_id, "username": data.username, "role": "resident"}


@app.post("/login")
def login(data:UserIn):
    conn = sqlite3.connect("requests.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    try:
        cur.execute("SELECT username, password_hash, role, id FROM users WHERE username = ?",
            (data.username,))
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    if row is None:
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    if not bcrypt.checkpw(data.password.encode(), row["password_hash"].encode()):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    payload = {
        "sub": data.username,
        "role": row["role"],
        "exp": datetime.now(timezone.utc) + timedelta(minutes=60),
        "id": row["id"],
}
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}



@app.get("/me")
def read_users_me(current_user: dict = Depends(get_current_user)):
    return current_user