from datetime import datetime, timezone
import json
import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Header, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="CMS Blog API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ARCHIVO_DB = "posts.json"
TOKEN_ADMIN = "admin-253709"


class PostIn(BaseModel):
    titulo: str
    slug: str
    contenido: str
    categoria: str
    estado: str = "BORRADOR"


class PostUpdate(BaseModel):
    titulo: Optional[str] = None
    slug: Optional[str] = None
    contenido: Optional[str] = None
    categoria: Optional[str] = None
    estado: Optional[str] = None


class PostOut(BaseModel):
    id: int
    titulo: str
    slug: str
    contenido: str
    categoria: str
    estado: str
    fecha_creacion: str


def leer_posts() -> list:
    if not os.path.exists(ARCHIVO_DB):
        return []
    with open(ARCHIVO_DB, "r", encoding="utf-8") as f:
        return json.load(f)


def guardar_posts(posts: list) -> None:
    with open(ARCHIVO_DB, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)


def validar_admin(x_admin_token: Optional[str]):
    if x_admin_token != TOKEN_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de administrador inválido o faltante"
        )


@app.get("/api/v1/cms/posts", response_model=List[PostOut])
def listar_posts(categoria: Optional[str] = None, estado: Optional[str] = None):
    posts = leer_posts()
    if categoria:
        posts = [p for p in posts if p["categoria"].lower() == categoria.lower()]
    if estado:
        posts = [p for p in posts if p["estado"].upper() == estado.upper()]
    return posts


@app.get("/api/v1/cms/posts/{post_id}", response_model=PostOut)
def obtener_post(post_id: int):
    posts = leer_posts()
    for p in posts:
        if p["id"] == post_id:
            return p
    raise HTTPException(status_code=404, detail="Publicación no encontrada")


@app.post("/api/v1/cms/posts", response_model=PostOut, status_code=201)
def crear_post(datos: PostIn, x_admin_token: Optional[str] = Header(default=None)):
    validar_admin(x_admin_token)
    posts = leer_posts()

    if any(p["slug"] == datos.slug for p in posts):
        raise HTTPException(status_code=400, detail="El slug ya existe")

    nuevo_id = max([p["id"] for p in posts], default=0) + 1
    nuevo_post = {
        "id": nuevo_id,
        "titulo": datos.titulo,
        "slug": datos.slug,
        "contenido": datos.contenido,
        "categoria": datos.categoria,
        "estado": datos.estado.upper(),
        "fecha_creacion": datetime.now(timezone.utc).isoformat()
    }
    posts.append(nuevo_post)
    guardar_posts(posts)
    return nuevo_post


@app.put("/api/v1/cms/posts/{post_id}", response_model=PostOut)
def actualizar_post(
    post_id: int,
    datos: PostUpdate,
    x_admin_token: Optional[str] = Header(default=None)
):
    validar_admin(x_admin_token)
    posts = leer_posts()

    for p in posts:
        if p["id"] == post_id:
            cambios = datos.model_dump(exclude_unset=True)
            for k, v in cambios.items():
                p[k] = v.upper() if k == "estado" else v
            guardar_posts(posts)
            return p

    raise HTTPException(status_code=404, detail="Publicación no encontrada")


@app.delete("/api/v1/cms/posts/{post_id}", status_code=204)
def eliminar_post(post_id: int, x_admin_token: Optional[str] = Header(default=None)):
    validar_admin(x_admin_token)
    posts = leer_posts()
    nuevos = [p for p in posts if p["id"] != post_id]

    if len(nuevos) == len(posts):
        raise HTTPException(status_code=404, detail="Publicación no encontrada")

    guardar_posts(nuevos)
    return None


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", reload=True)