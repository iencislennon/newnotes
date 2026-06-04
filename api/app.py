from fastapi import FastAPI, HTTPException, Form, Depends
from api.db import create_db_and_tables, get_async_session, Note
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from sqlalchemy import select
from uuid import UUID
import api.auth as auth

@asynccontextmanager
async def lifespan(app:FastAPI):
    await create_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan)
app.include_router(auth.router)

@app.post('/upload')
async def upload_note(title:str = Form(""), info:str = Form(""), session: AsyncSession = Depends(get_async_session)):
    try:
        note = Note(
            title=title,
            info = info
        )
        session.add(note)
        await session.commit()
        await session.refresh(note)
        return note
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/get_note/{id}')
async def get_note(id: UUID, session: AsyncSession = Depends(get_async_session)):
    result = await session.execute(select(Note).where(Note.id==id))
    note = result.scalar_one_or_none()
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note