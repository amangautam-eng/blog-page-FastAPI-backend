from typing import List,Annotated

from fastapi import APIRouter,status,Depends,HTTPException,Query
from fastapi.exception_handlers import http_exception_handler,request_validation_exception_handler

from sqlalchemy import select,func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from contextlib import asynccontextmanager

from app.db.models import User,Post
from app.db.db_config import Base,engine,get_db
from app.schema.post import PostResponse,PostCreate,PagenatedPostResponse
from app.services.authentication import CurrentUser



router=APIRouter(prefix="/blogs")

@router.get("/",response_model=PagenatedPostResponse)
async def get_all_blogs(
    skip:Annotated[int, Query(ge=0)]=0,
    limit:Annotated[int,Query(ge=1,le=100)]=10,
    db:Annotated[AsyncSession,Depends(get_db)]=None,
    ):
    total_result = await db.execute(select(func.count(Post.id)))
    total = total_result.scalar_one() or 0

    posts=await db.execute(
        select(Post)
        .options(selectinload(Post.author))
        .order_by(Post.date_posted.desc())
        .offset(skip)
        .limit(limit)
    )
    result=posts.scalars().all()
    has_more = skip + len(result) < total

    return PagenatedPostResponse(
        post=[PostResponse.model_validate(post) for post in result ],
        total=total,
        skip=skip,
        limit=limit,
        has_more=has_more
    )

@router.get("/{blog_id}",response_model=PostResponse)
async def get_blogs_by_id(blog_id:int,db:Annotated[AsyncSession,Depends(get_db)]):

    posts=await db.execute(
        select(Post)
        .options(selectinload(Post.author))
        .where(Post.id==blog_id),
    )
    result=posts.scalars().first()
    if not result:
        raise HTTPException(status_code=404,detail="No Blogs with this id")
    return result

    
@router.post("/",response_model=PostResponse)
async def post_a_blog(blog:PostCreate,currentUser:CurrentUser,db:Annotated[AsyncSession,Depends(get_db)]):

    new_blog=Post(
        title=blog.title,
        content=blog.content,
        user_id=currentUser.id
    )

    db.add(new_blog)
    await db.commit()
    await db.refresh(new_blog,attribute_names=["author"])

    return new_blog

@router.delete("/{blog_id}")
async def delete_blog(
    blog_id:int,
    current_user:CurrentUser,
    db:Annotated[AsyncSession,Depends(get_db)],
    ):

    result=await db.execute(
        select(Post).where(Post.id==blog_id)
    )
    post=result.scalars().first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Blog not found"
        )
    if post.user_id!=current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorised to delete this"
        )

    await db.delete(post)
    await db.commit()

    return post