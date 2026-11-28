from datetime import datetime
from typing import List
from pydantic import BaseModel,Field,ConfigDict,EmailStr



class UserBase(BaseModel):
    username:str=Field(min_length=1,max_length=50)
    email:EmailStr=Field(max_length=120)

class UserCreate(UserBase):
    password:str=Field(min_length=8)

class UserPublic(BaseModel):
    model_config=ConfigDict(from_attributes=True)

    id:int
    username:str
    email:EmailStr

class UserPrivate(UserPublic):
    email:EmailStr

class PostBase(BaseModel):
    title: str
    content: str

class PostCreate(PostBase):
    pass

class PostResponse(PostBase):

    model_config=ConfigDict(from_attributes=True)

    id: int 
    user_id:int
    date_posted: datetime
    author: UserPublic

class PagenatedPostResponse(BaseModel):
    post: List[PostResponse]
    total: int
    skip: int 
    limit: int
    has_more: bool

class Token(BaseModel):
    access_token:str
    token_type:str
    user_id:int
    email:EmailStr


class Login(BaseModel):
    email:EmailStr
    password:str