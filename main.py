import asyncio

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, Request, Cookie,File,Form,status
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, Response, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import jwt
from datetime import datetime, timedelta
import bcrypt
from src.db.models import Message, Problem, Responce, User, engine, async_session , Base
from config import settings

ALGORITHM = "HS256"

app = FastAPI()
app.mount("/static/", StaticFiles(directory="static"), name="static")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
templates = Jinja2Templates(directory="src/templates")

SECRET_KEY = settings.secret_key

async def get_session():
    async with async_session() as session:
        yield session

def get_current_user(access_token: str = Cookie(None)):
    if not access_token:
        raise HTTPException(status_code=401, detail="Неавторизовано")
    try:
        payload = jwt.decode(access_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        role = payload.get("role")
        if user_id is None or role is None:
            raise HTTPException(status_code=401)
        return user_id, role
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Недійсний токен")

@app.get("/")
async def home(request: Request):
    return {'message':'Вітаємо на нашому сайті!)'}

@app.get("/register")
async def create_user1(request: Request):
    return templates.TemplateResponse('register.html',{'request':request})

@app.post("/register")
async def create_user2(request: Request,username:str=Form(), password:str=Form(),email:str=Form(), session: AsyncSession = Depends(get_session)):
    new_user = User(username = username, email= email)
    new_user.set_password(raw_password=password)
    session.add(new_user)
    await session.commit()
    await session.refresh(new_user)
    return templates.TemplateResponse('register.html',{'request':request,'message':'ви успішно створили акаунт!'})

@app.get("/login")
async def aut_user1(request: Request, error:str = None):
    return templates.TemplateResponse('login.html', {'request': request,'error':error})

@app.post("/login")
async def aut_user2(
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = Depends(get_session)
):
    user_select = await session.execute( select(User).filter(User.username == form_data.username))
    user = user_select.scalars().first()

    if not user or not bcrypt.checkpw(form_data.password.encode(), user.password.encode()):
        return RedirectResponse(url="/login/?error=Пароль або логін невірний, спробуйте ще раз", status_code=302)

    token_data = {
        "user_id": user.id,
        "role": "admin" if user.is_admin else "user",
        "exp": datetime.utcnow() + timedelta(hours=1)
    }
    token = jwt.encode(token_data, SECRET_KEY, algorithm=ALGORITHM)

    response = RedirectResponse(url="/", status_code=302)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=60*60*24*3,
        samesite="lax"
    )
    return response
    
@app.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    return {"message": "Ви вийшли з системи"}

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.on_event("startup")
async def on_startup():
    await init_db()


# @app.get("/")
# async def index(request: Request):
#     return templates.TemplateResponse(request=request, name="index.html", context=dict(message="Hello, World!"))

if __name__ == "__main__":
    # asyncio.run(create_db())
    uvicorn.run("main:app")