from typing import Annotated,List

from fastapi import APIRouter,status,Depends,HTTPException,Form,Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select,func
from sqlalchemy.orm import selectinload

from app.db.db_config import get_db
from app.db.models import User,Post
from app.schema.post import UserPublic,UserPrivate,UserCreate,PostResponse,Token,Login

from datetime import timedelta
from app.services.authentication import create_access_token,hash_password,oauth,verify_access_token,verify_password,CurrentUser
from pydantic import TypeAdapter,EmailStr
from app.config import setting
router=APIRouter(prefix="/users")

@router.post("/",response_model=UserPrivate,
             status_code=status.HTTP_201_CREATED,
             )
async def create_user(user:UserCreate,db: Annotated[AsyncSession,Depends(get_db)]):
    print(user)
    result=await db.execute(
        select(User).where(func.lower(User.email)==user.email.lower())
        )
    existing_user=result.scalars().first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already exist"
            )

    new_user=User(
        username=user.username,
        email=user.email.lower(),
        password_hash=hash_password(user.password)
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    return new_user

@router.post("/token")
async def login_for_access_token(
    formdata:Login,
    db:Annotated[AsyncSession,Depends(get_db)],
    response:Response
):


    result=await db.execute(
        select(User).where(User.email==formdata.email)
    )

    user=result.scalars().first()
    if not user or not verify_password(formdata.password,user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="incorrect email or password",
            headers={"WWW-Authenticate":"Bearer"}
        )

    #Create access token with user id as subject
    access_token_expires=timedelta(minutes=setting.access_token_expire_minutes)

    access_token=create_access_token(data={"sub":str(user.id)},expires_delta=access_token_expires)

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,     # Blocks JavaScript access (XSS protection)
        max_age=3600,      # 1 hour in seconds
        samesite="none" if setting.cookie_secure else "lax",  # "none" lets a frontend on another domain send the cookie
        secure=setting.cookie_secure  # True in production (HTTPS)
    )
    return {
        "message":"LoginSuccesfull"
    }


@router.post("/logout")
async def logout(response:Response):
    response.delete_cookie("access_token",secure=setting.cookie_secure,samesite="none" if setting.cookie_secure else "lax")
    return {"message":"Logged out"}


@router.get("/me",response_model=UserPrivate)
async def get_current_user(
    current_user:CurrentUser):
    #Get the currently authenticated user
    return current_user


@router.get("/{user_id}",response_model=UserPublic)
async def get_user_by_id(user_id:int,db: Annotated[AsyncSession,Depends(get_db)]):
    result=await db.execute(
            select(User).where(User.id==user_id)
            )
    user=result.scalars().first()

    if user:
        return user

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                        detail="User does not exist")

@router.get("/",response_model=List[UserPublic])
async def get_all_user(db: Annotated[AsyncSession,Depends(get_db)]):
    result=await db.execute(
            select(User)
            )
    user=result.scalars().all()

    if user:
        return user

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                        detail="NO Users available")


@router.get("/{user_id}/blogs",response_model=List[PostResponse])
async def get_users_post(user_id:int,db: Annotated[AsyncSession,Depends(get_db)]):
    user=await db.execute(
                select(User)
                .where(User.id==user_id)
                )
    result=user.scalars().first()
    
    if not result: 
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="User does not exist")
    total_result = await db.execute(select(func.count(Post.id)))
    total = total_result.scalar_one() or 0
    posts=await db.execute(
                select(Post)
                .options(selectinload(Post.author))
                .where(Post.user_id==user_id)
                )
    blogs=posts.scalars().all()

    return blogs


@router.delete("/{user_id}",status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id:int,current_user:CurrentUser,db: Annotated[AsyncSession,Depends(get_db)]):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorised to delete"
        )
    result=await db.execute(
        select(User)
        .where(User.id==user_id)
    )
    user=result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found or not authorised"
        )

    await db.delete(user)
    await db.commit()




