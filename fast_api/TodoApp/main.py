from fastapi import FastAPI, Request
from httpx import request
import models
from database import engine
from routers import auth, todos, admin, users, whisper, exercises
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles


app = FastAPI()

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="statics"), name="statics")

models.Base.metadata.create_all(bind=engine)


@app.get("/")
def test(request: Request):
    return templates.TemplateResponse(request=request, name="home.html")

@app.get("/healthy")
def healthy_check():
    return {"status": "Todo is healthy and running!"}


app.include_router(auth.router)
app.include_router(todos.router)
app.include_router(admin.router)
app.include_router(users.router)
app.include_router(whisper.router)
app.include_router(exercises.router)