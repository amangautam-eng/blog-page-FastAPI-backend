from fastapi import FastAPI
import uvicorn

from contextlib import asynccontextmanager

from app.routes import user_routes,blog_routes
from app.db.db_config import engine,Base
from fastapi.middleware.cors import CORSMiddleware
from app.config import setting

@asynccontextmanager
async def lifespan(__app:FastAPI):
    #Startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    #shutdown
    await engine.dispose()

app=FastAPI(lifespan=lifespan,debug=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[setting.frontend_url],  # Only your frontend may call this API
    allow_credentials=True,  # Needed so the login cookie is sent
    allow_methods=["*"],  # Allows GET, POST, PUT, DELETE, OPTIONS, etc.
    allow_headers=["*"],  # Allows custom headers like Authorization or Content-Type
)

app.include_router(user_routes.router,tags=["users"])
app.include_router(blog_routes.router,tags=["posts"])

@app.get("/")
def get_health():
    return {
        "message":"OK"
    }

@app.get("/about")
def get_about():
    return {
        "from Owner":"hello to our blog page"
    }

@app.get("/test")
def test():
    return {"message":"Hi ankit"}

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000,reload=True)