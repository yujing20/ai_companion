from models import SessionLocal, Session, Message

def create_session(name: str, nature: str):
    db = SessionLocal()
    try:
        new_session = Session(name=name, nature=nature)
        db.add(new_session)
        db.commit()
        db.refresh(new_session)
        return new_session.id
    finally:
        db.close()

def get_all_sessions():
    db = SessionLocal()
    try:
        return db.query(Session).order_by(Session.created_at.desc()).all()
    finally:
        db.close()

def get_session(session_id: int):
    db = SessionLocal()
    try:
        return db.query(Session).filter(Session.id == session_id).first()
    finally:
        db.close()

def add_message(session_id: int, role: str, content: str):
    db = SessionLocal()
    try:
        msg = Message(session_id=session_id, role=role, content=content)
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg.id
    finally:
        db.close()

def get_messages(session_id: int):
    db = SessionLocal()
    try:
        return db.query(Message).filter(Message.session_id == session_id).order_by(Message.id.asc()).all()
    finally:
        db.close()

def delete_session(session_id: int):
    db = SessionLocal()
    try:
        session = db.query(Session).filter(Session.id == session_id).first()
        if session:
            db.delete(session)
            db.commit()
            return True
        return False
    finally:
        db.close()