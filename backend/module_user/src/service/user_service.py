from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from module_agent import AgentProfile
from moudles_common import BaseService, ServiceError

from ..convert.user_convert import user_to_vo
from ..model import User


class UserService(BaseService):
    def get_user(self, user_id: str) -> dict | None:
        user = self.db.get(User, user_id)
        return user_to_vo(user) if user else None

    def register_user(self, username: str, password: str, provider: str, model: str) -> dict:
        user = User(username=username, password_hash=generate_password_hash(password))
        self.db.add(user)
        try:
            self.db.flush()
            self.db.add(
                AgentProfile(user_id=user.id, name="资讯助手", provider=provider, model=model)
            )
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ServiceError("conflict", "用户名已存在") from None
        return user_to_vo(user)

    def authenticate(self, username: str, password: str) -> dict:
        user = self.db.scalar(select(User).where(User.username == username))
        if user is None or not check_password_hash(user.password_hash, password):
            raise ServiceError("invalid_credentials", "用户名或密码错误")
        return user_to_vo(user)
