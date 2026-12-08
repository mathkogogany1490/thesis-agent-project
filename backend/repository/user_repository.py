from sqlalchemy import select

from model.user import User


class UserRepository:
    def __init__(self, db):
        self.db = db

    def add(self, user):
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def find_by_email(self, email):
        return self.db.scalar(select(User).where(User.email == email))

    def find(self, user_id):
        return self.db.get(User, user_id)
