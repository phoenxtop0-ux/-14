from contextlib import asynccontextmanager
from typing import Annotated, Literal
from time import monotonic
import secrets
import sqlite3

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from db import connection, initialize, matches
import queries

@asynccontextmanager
async def lifespan(app):
    initialize()
    yield

app = FastAPI(title="Линия", lifespan=lifespan)
sessions = {}

class Payload(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

class Login(Payload):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)

class Poster(Payload):
    title: str = Field(min_length=1, max_length=70)
    price_rub: int = Field(strict=True, ge=1, le=1000000)
    artwork: Literal["tide","arc","field"]
    category_id: int = Field(strict=True, gt=0)

class Review(Payload):
    body: str = Field(min_length=1, max_length=500)

def optional_user(line_session: Annotated[str | None, Cookie()] = None):
    token = sessions.get(line_session)
    if not token or token[1] <= monotonic():
        sessions.pop(line_session, None)
        return None
    return token[0]

def current(user=Depends(optional_user)):
    if user is None:
        raise HTTPException(401, "Требуется вход")
    return user

def editor(user=Depends(current)):
    if user["role"] != "editor":
        raise HTTPException(403, "Требуются права редактора")
    return user

def required(value):
    if value is None:
        raise HTTPException(404, "Постер не найден")
    return value

@app.exception_handler(sqlite3.IntegrityError)
async def invalid_relation(request, exc):
    return JSONResponse(status_code=409, content={"detail":"Название уже занято или категория не существует"})

@app.post("/api/login")
def login(data: Login, response: Response):
    with connection() as db:
        row = db.execute("SELECT * FROM users WHERE username=?", (data.username,)).fetchone()
    if not row or not matches(data.password, row["password_hash"]):
        raise HTTPException(401, "Проверьте логин и пароль")
    user = {k: row[k] for k in ("id", "username", "role")}
    key = secrets.token_urlsafe(32)
    sessions[key] = (user, monotonic() + 7200)
    response.set_cookie("line_session", key, httponly=True, samesite="strict", max_age=7200)
    return user

@app.get("/api/me")
def me(user=Depends(optional_user)):
    return user

@app.post("/api/logout", status_code=204)
def logout(line_session: Annotated[str | None, Cookie()] = None):
    sessions.pop(line_session, None)
    response = Response(status_code=204)
    response.delete_cookie("line_session")
    return response

@app.get("/api/categories")
def categories():
    with connection() as db:
        return [dict(r) for r in db.execute("SELECT id,name FROM categories ORDER BY id")]

@app.get("/api/posters")
def list_posters():
    with connection() as db:
        return queries.all_posters(db)

@app.get("/api/posters/{poster_id}")
def get_poster(poster_id: int):
    with connection() as db:
        return required(queries.one(db, poster_id))

@app.post("/api/posters", status_code=201)
def create_poster(data: Poster, user=Depends(editor)):
    with connection() as db:
        return queries.create(db, **data.model_dump())

@app.put("/api/posters/{poster_id}")
def update_poster(poster_id: int, data: Poster, user=Depends(editor)):
    with connection() as db:
        return required(queries.update(db, poster_id, **data.model_dump()))

@app.delete("/api/posters/{poster_id}", status_code=204)
def delete_poster(poster_id: int, user=Depends(editor)):
    with connection() as db:
        if not queries.delete(db, poster_id):
            raise HTTPException(404, "Постер не найден")
    return Response(status_code=204)

@app.get("/api/posters/{poster_id}/reviews")
def reviews(poster_id: int):
    with connection() as db:
        return required(queries.with_reviews(db, poster_id))

@app.post("/api/posters/{poster_id}/reviews", status_code=201)
def add_review(poster_id: int, data: Review, user=Depends(current)):
    with connection() as db:
        required(queries.one(db, poster_id))
        key = db.execute("INSERT INTO reviews (poster_id,user_id,body) VALUES (?,?,?)",
                         (poster_id, user["id"], data.body)).lastrowid
        row = db.execute("SELECT id,body,created_at FROM reviews WHERE id=?", (key,)).fetchone()
        return {**dict(row), "username": user["username"]}
