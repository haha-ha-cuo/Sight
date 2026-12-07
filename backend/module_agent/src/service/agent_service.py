from sqlalchemy import select

from moudles_common import BaseService

from ..convert.agent_convert import agent_to_vo
from ..model import AgentProfile


class AgentService(BaseService):
    def list_agents(self, user_id: str) -> list[dict]:
        rows = self.db.scalars(
            select(AgentProfile)
            .where(AgentProfile.user_id == user_id)
            .order_by(AgentProfile.created_at)
        )
        return [agent_to_vo(row) for row in rows]

    def get_agent(self, user_id: str, agent_id: str) -> dict:
        return agent_to_vo(self._owned(AgentProfile, user_id, agent_id))

    def create_agent(self, user_id: str, fields: dict) -> dict:
        self._check_capacity(AgentProfile, user_id, 20, " Agent")
        profile = AgentProfile(user_id=user_id, **fields)
        self.db.add(profile)
        self.db.commit()
        return agent_to_vo(profile)

    def update_agent(self, user_id: str, agent_id: str, fields: dict) -> dict:
        profile = self._owned(AgentProfile, user_id, agent_id)
        for key in ("name", "provider", "model", "system_prompt"):
            setattr(profile, key, fields[key])
        self.db.commit()
        return agent_to_vo(profile)

    def remove_agent(self, user_id: str, agent_id: str) -> None:
        self._remove(AgentProfile, user_id, agent_id)
