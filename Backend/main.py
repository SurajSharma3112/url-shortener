from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
import shortuuid
from fastapi.responses import RedirectResponse
from fastapi import HTTPException
from database import SessionLocal, URL
from dotenv import load_dotenv
import os
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

class URLRequest(BaseModel):
    long_url: str

load_dotenv()  # Load environment variables from .env file

Frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173/")  # Default to localhost if not set
Base_url = os.getenv("BASE_URL", "http://localhost:8000")  # Default to localhost if not set

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # we'll confirm this port once React is running
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency: gives each request its own DB session, and closes it afterward
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post("/shorten")
def shorten_url(request: URLRequest, db: Session = Depends(get_db)):
    short_code = shortuuid.ShortUUID().random(length=6)

    new_url = URL(short_code=short_code, long_url=request.long_url)
    db.add(new_url)
    db.commit()
    db.refresh(new_url)

    return {
        "short_code": short_code,
        "short_url": f"{Base_url}/{short_code}",
    }


@app.get("/{short_code}")
def redirect_to_url(short_code: str, db: Session = Depends(get_db)):
    url_entry = db.query(URL).filter(URL.short_code == short_code).first()
    if url_entry is None:
        raise HTTPException(status_code=404, detail="Short URL not found")
    db.commit()
    return RedirectResponse(url=url_entry.long_url)
