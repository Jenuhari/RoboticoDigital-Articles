from fastapi import FastAPI, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


DATABASE_URL = "sqlite:///./articles.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

app = FastAPI()

class Article(Base):
    __tablename__ = "articles"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    content = Column(Text, index=True)
    author = Column(String, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True, default=None)

Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ArticleCreate(BaseModel):
    title: str
    content: str
    author: str

class ArticleUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    author: Optional[str] = None

class ArticleResponse(BaseModel):
    id: int
    title: str
    content: str
    author: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    class Config:
        orm_mode = True


@app.post("/articles", response_model=ArticleResponse, status_code=status.HTTP_201_CREATED)
def create_article(article: ArticleCreate, db: Session = Depends(get_db)):
    db_article = Article(title=article.title, content=article.content, author=article.author)
    db.add(db_article)
    db.commit()
    db.refresh(db_article)
    return db_article


@app.get("/articles", response_model=List[ArticleResponse], status_code=status.HTTP_200_OK)
def get_articles(page: int = Query(1, ge=1), limit: int = Query(10, ge=1), db: Session = Depends(get_db)):
    offset = (page - 1) * limit
    articles = db.query(Article).offset(offset).limit(limit).all()
    if not articles:
        raise HTTPException(status_code=status.HTTP_204_NO_CONTENT, detail="No articles found")
    return articles


@app.get("/articles/search", response_model=List[ArticleResponse], status_code=status.HTTP_200_OK)
def search_articles(keyword: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    keyword_filter = f"%{keyword}%"
    articles = db.query(Article).filter(
        Article.title.ilike(keyword_filter) | Article.content.ilike(keyword_filter)
    ).all()
    if not articles:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No matching articles found")
    return articles


@app.put("/articles/{id}", response_model=ArticleResponse)
def update_article(id: int, article: ArticleUpdate, db: Session = Depends(get_db)):
    ArticleResponse.status_code = status.HTTP_202_ACCEPTED
    db_article = db.query(Article).filter(Article.id == id).first()
    if not db_article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    if article.title is not None:
        db_article.title = article.title
    if article.content is not None:
        db_article.content = article.content
    if article.author is not None:
        db_article.author = article.author
    db.commit()
    db.refresh(db_article)
    return db_article


@app.delete("/articles/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_article(id: int, db: Session = Depends(get_db)):
    db_article = db.query(Article).filter(Article.id == id).first()
    if not db_article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    db.delete(db_article)
    db_article.deleted_at = datetime.utcnow()
    db.commit()
    return
