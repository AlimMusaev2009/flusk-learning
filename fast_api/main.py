from contextlib import asynccontextmanager
from typing import List, Annotated
import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from src.services.redis_db import RedisClient

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
VISITS_KEY = "visits"


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis_cli = RedisClient()
    app.state.redis_connected = app.state.redis_cli.get_redis_client()
    yield


app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


class Item(BaseModel):
    name: str
    price: float


class ItemResponse(Item):
    id: int


class User(BaseModel):
    name: str
    items: list[Item] = []


user = User(name="xxxtentancion", items=[])


def find_item_index(item_id: int) -> int:
    if item_id < 0 or item_id >= len(user.items):
        raise HTTPException(status_code=404, detail="Item not found")
    return item_id


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    redis_cli = request.app.state.redis_cli
    connected = request.app.state.redis_connected

    visits = 0
    if connected:
        visits = redis_cli.increment_counter(VISITS_KEY)
    else:
        connected = redis_cli.get_redis_client()
        if connected:
            request.app.state.redis_connected = True
            visits = redis_cli.increment_counter(VISITS_KEY)

    status_text = "Redis подключён" if connected else "Redis недоступен"

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": user,
            "user_items": list(enumerate(user.items)),
            "visits": visits,
            "redis_status": status_text,
            "redis_connected": connected,
        },
    )


@app.post("/items/", response_model=ItemResponse)
async def create_item(item: Item):
    user.items.append(item)
    return ItemResponse(id=len(user.items) - 1, **item.model_dump())


@app.get("/items/", response_model=list[ItemResponse])
async def read_items():
    return [
        ItemResponse(id=i, **item.model_dump())
        for i, item in enumerate(user.items)
    ]


@app.get("/items/{item_id}", response_model=ItemResponse)
async def read_item(item_id: int):
    idx = find_item_index(item_id)
    item = user.items[idx]
    return ItemResponse(id=idx, **item.model_dump())


@app.put("/items/{item_id}", response_model=ItemResponse)
async def update_item(item_id: int, item: Item):
    idx = find_item_index(item_id)
    user.items[idx] = item
    return ItemResponse(id=idx, **item.model_dump())


@app.delete("/items/{item_id}", response_model=ItemResponse)
async def delete_item(item_id: int):
    idx = find_item_index(item_id)
    deleted = user.items.pop(idx)
    return ItemResponse(id=idx, **deleted.model_dump())


@app.post("/upload/")
async def upload_files(
    files: Annotated[List[UploadFile], File(description="Upload PNG/JPG files")],
):
    upload_dir = Path("uploads")
    upload_dir.mkdir(exist_ok=True)

    results = []
    for file in files:
        if not file.filename:
            continue

        ext = Path(file.filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File {file.filename} has unsupported extension. Allowed: PNG, JPG, JPEG",
            )

        safe_name = os.path.basename(file.filename)
        content = await file.read()
        target = upload_dir / safe_name
        with open(target, "wb") as f:
            f.write(content)
        results.append({"filename": safe_name, "size": len(content)})

    return {"message": "Files uploaded successfully", "files": results}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
