from datetime import timedelta
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from .analyzer import analyze
from .db import Base, Ticket, engine, get_db, now
from .schemas import TicketIn, TicketOut, TicketPage, TicketPatch

app = FastAPI(title="TicketLens API")


@app.on_event("startup")
def init_db():
    Base.metadata.create_all(engine)


def _get_or_404(db: Session, ticket_id: int) -> Ticket:
    t = db.get(Ticket, ticket_id)
    if not t:
        raise HTTPException(404, "Ticket not found")
    return t


def _apply(t: Ticket, a: dict):
    t.category, t.priority, t.sentiment = a["category"], a["priority"], a["sentiment"]
    t.sentiment_score, t.suggestion, t.analysis_source = a["sentiment_score"], a["suggestion"], a["source"]


@app.post("/api/tickets", response_model=TicketOut, status_code=201)
def create_ticket(body: TicketIn, db: Session = Depends(get_db)):
    t = Ticket(title=body.title.strip(), description=body.description.strip(),
               customer_email=body.customer_email)
    _apply(t, analyze(t.title, t.description))
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


PRIORITY_RANK = case({"Critical": 0, "High": 1, "Medium": 2, "Low": 3}, value=Ticket.priority, else_=4)


@app.get("/api/tickets", response_model=TicketPage)
def list_tickets(
    q: Optional[str] = None, status: Optional[str] = None, category: Optional[str] = None,
    priority: Optional[str] = None, sentiment: Optional[str] = None,
    sort: str = Query("newest", pattern="^(newest|oldest|priority)$"),
    limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Ticket)
    if q:
        esc = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{esc}%"
        stmt = stmt.where(or_(Ticket.title.ilike(like, escape="\\"), Ticket.description.ilike(like, escape="\\"),
                              Ticket.customer_email.ilike(like, escape="\\")))
    for col, val in ((Ticket.status, status), (Ticket.category, category),
                     (Ticket.priority, priority), (Ticket.sentiment, sentiment)):
        if val:
            stmt = stmt.where(col == val)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    order = {"newest": [Ticket.created_at.desc()], "oldest": [Ticket.created_at.asc()],
             "priority": [PRIORITY_RANK, Ticket.created_at.desc()]}[sort]
    items = db.scalars(stmt.order_by(*order).limit(limit).offset(offset)).all()
    return {"total": total, "items": items}


@app.get("/api/tickets/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, ticket_id)


@app.patch("/api/tickets/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: int, body: TicketPatch, db: Session = Depends(get_db)):
    t = _get_or_404(db, ticket_id)
    for k, v in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    return t


@app.post("/api/tickets/{ticket_id}/reanalyze", response_model=TicketOut)
def reanalyze(ticket_id: int, db: Session = Depends(get_db)):
    t = _get_or_404(db, ticket_id)
    _apply(t, analyze(t.title, t.description))
    db.commit()
    db.refresh(t)
    return t


@app.delete("/api/tickets/{ticket_id}", status_code=204)
def delete_ticket(ticket_id: int, db: Session = Depends(get_db)):
    db.delete(_get_or_404(db, ticket_id))
    db.commit()
    return Response(status_code=204)


@app.get("/api/stats")
def stats(db: Session = Depends(get_db)):
    def group(col):
        return {k: v for k, v in db.execute(select(col, func.count()).group_by(col)).all()}

    since = now() - timedelta(days=6)
    day = func.date(Ticket.created_at)
    per_day = {str(d): c for d, c in db.execute(
        select(day, func.count()).where(Ticket.created_at >= since.replace(hour=0, minute=0, second=0))
        .group_by(day)).all()}
    last7 = [{"date": str((since + timedelta(days=i)).date()),
              "count": per_day.get(str((since + timedelta(days=i)).date()), 0)} for i in range(7)]
    active = Ticket.status.in_(["open", "in_progress"])
    return {
        "total": db.scalar(select(func.count(Ticket.id))),
        "open_critical": db.scalar(select(func.count(Ticket.id)).where(active, Ticket.priority == "Critical")),
        "by_status": group(Ticket.status), "by_priority": group(Ticket.priority),
        "by_category": group(Ticket.category), "by_sentiment": group(Ticket.sentiment),
        "last7": last7,
    }
