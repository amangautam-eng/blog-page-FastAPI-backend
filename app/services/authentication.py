from datetime import UTC,datetime,timedelta
from typing import Annotated

import jwt 
from fastapi import Depends,HTTPException,status,Cookie
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select 
from sqlalchemy.ext.asyncio import AsyncSession
from pwdlib import PasswordHash

from app.config import setting
from app.db.db_config import get_db
from app.db.models import User

password_hash=PasswordHash.recommended()

oauth=OAuth2PasswordBearer(tokenUrl="/users/token")

def hash_password(password:str)->str:

    return password_hash.hash(password)

def verify_password(plain_password:str,hash_password:str)->bool:

    return password_hash.verify(plain_password,hash_password)


def create_access_token(data:dict, expires_delta: timedelta | None=None)->str:
    """Create a jwt token"""
    to_encode=data.copy()

    if expires_delta:
        expire=datetime.now(UTC) + expires_delta
    else:
        expire=datetime.now(UTC) + timedelta(minutes=setting.access_token_expire_minutes)

    to_encode.update({"exp":expire})
    encoded_jwt=jwt.encode(
        to_encode,
        setting.secret_key.get_secret_value(),
        algorithm=setting.algorithm,
    )

    return encoded_jwt

def verify_access_token(token:str)->str:
    """Verify a jwt acces token and return the subject (user id ) if valid"""

    try:
        payload=jwt.decode(
            token,
            setting.secret_key.get_secret_value(),
            algorithms=[setting.algorithm],
            options={"require":["exp","sub"]},
        )
    except jwt.InvalidTokenError:
        return None
    else:
        return payload.get("sub")

async def get_current_user(
    token:Annotated[str,Cookie(alias="access_token")],
    db:Annotated[AsyncSession,Depends(get_db)]
):
    #Get the currently authenticated user
    user_id=verify_access_token(token)

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate":"Bearer"}
        )

    try:
        user_id_int=int(user_id)
    except(TypeError,ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Invalid or expired token",headers={"WWW-Authenticate":"Bearer"})

    result = await db.execute(select(User).where(User.id == user_id_int))
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate":"Bearer"}
        )
    return user

CurrentUser=Annotated[User,Depends(get_current_user)]
