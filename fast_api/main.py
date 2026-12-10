from contextlib import asynccontextmanager
from typing import List, Annotated
import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request, UploadFile, File
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from src.services.redis_db import RedisClient


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis_cli = RedisClient()
    app.state.redis_cli.get_redis_client()
    yield


app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


class Item(BaseModel):
    name: str
    price: float


class User(BaseModel):
    name: str
    items: dict[int, Item]


user = User(name="xxxtentancion", items={})
next_item_id = 1


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "message": f"hello {user.name}",
            "user_items": user.items,
        },
    )


@app.post("/items/")
async def create_item(item: Item, request: Request):
    global next_item_id
    redis_cli = request.app.state.redis_cli
    redis_cli.set_redis_key("1", 100)
    print(redis_cli.get_redis_key("1"))

    item_id = next_item_id
    next_item_id += 1
    user.items[item_id] = item
    return {"id": item_id, "item": item}


@app.post("/upload/")
async def upload_files(
    files: Annotated[List[UploadFile], File(description="Upload multiple files")],
):
    upload_dir = Path("uploads")
    upload_dir.mkdir(exist_ok=True)

    results = []
    for file in files:
        if not file.filename:
            continue
        safe_name = os.path.basename(file.filename)
        content = await file.read()
        target = upload_dir / safe_name
        with open(target, "wb") as f:
            f.write(content)
        results.append({"filename": safe_name, "size": len(content)})
    return {"message": "Files uploaded successfully", "files": results}


@app.get("/items/{item_id}")
async def read_item(item_id: int):
    if item_id in user.items:
        return user.items[item_id]
    return {"error": "Item not found"}


@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    if item_id in user.items:
        user.items[item_id] = item
        return {"message": "Item updated", "item": item}
    return {"error": "Item not found"}


@app.delete("/items/{item_id}")
async def delete_item(item_id: int):
    if item_id in user.items:
        deleted_item = user.items.pop(item_id)
        return {"message": "Item deleted", "item": deleted_item}
    return {"error": "Item not found"}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
