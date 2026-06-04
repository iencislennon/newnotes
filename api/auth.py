from datetime import timedelta, datetime
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette import status
from api.db import get_async_session, User
import bcrypt
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
router = APIRouter(
    prefix='/auth',
    tags=['auth']
)

SECRET_KEY = "bhiruweoty3482r9uwpfyGJFesfeeawweVIfeAKrfw4esZB34rwjbehkskDLIHhdafwbvgwi48t903roghfiesbuvdkxjznk"
ALGORITHM = 'HS256'

oauth2_bearer = OAuth2PasswordBearer(tokenUrl='auth/token')

class UserRequest(BaseModel):
    user_name: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

async def get_db(db: AsyncSession = Depends(get_async_session)):
    try:
        yield db
    finally:
        await db.close()

db_dependency = Annotated[AsyncSession, Depends(get_async_session)]

@router.post('/', status_code=status.HTTP_201_CREATED)
async def create_user(db:db_dependency, create_user_request: UserRequest):
    create_user_model = User(user_name = create_user_request.user_name, 
                            hashed_password=bcrypt.hashpw(create_user_request.password.encode(), bcrypt.gensalt()).decode())
    db.add(create_user_model)
    await db.commit()
async def authenticate_user(username: str, password: str, db: AsyncSession):
    result = await db.execute(select(User).where(User.user_name==username))
    user = result.scalar_one_or_none()
    if not user:
        return False
    if not bcrypt.checkpw(password.encode(), user.hashed_password.encode()):
        return False
    return user

def create_access_token(username:str, user_id, expires_data: timedelta):
    encode = {'sub': username, 'id':str(user_id)}
    expires = datetime.utcnow() + expires_data
    encode.update({'exp': expires})
    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)

@router.post('/token', response_model=Token)
async def logit_for_access_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db:AsyncSession = Depends(get_async_session)):
    user = await authenticate_user(form_data.username, form_data.password, db)
    if not user:
        raise HTTPException(status_code=401, detail="could not find a user")
    token = create_access_token(user.user_name, user.id, timedelta(minutes=20))

    return {"access_token": token, "token_type": "bearer"}

async def get_current_user(token: Annotated[str, Depends(oauth2_bearer)]):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get('sub')
        user_id: str = payload.get('id')
        if username is None or user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail='Could not validate user.')
        return {'username': username, 'id': user_id}
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail='Could not validate user.')