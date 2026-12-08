"""清单生成用例：授权与快照准备、无事务推理、保存成功结果。"""

from module_agent import AgentService
from module_source import SourceService
from module_task import create_task
from moudles_common import PROVIDER_KEYS, BaseService, ai_available

from ..convert.digest_convert import generation_to_vo
from .digest_service import DigestService
from .generation_service import generate_digest


class DigestUnavailableError(ValueError):
    """当前模型配置无法执行请求的生成模式。"""


class DigestGenerationService(BaseService):
    async def create_digest(self, user_id, urls, limit, mode, demo, agent_id, requirement, config):
        config = dict(config)
        profile = {
            "id": None,
            "name": "默认 Agent",
            "provider": config["SIGHT_PROVIDER"],
            "model": config["SIGHT_MODEL"],
            "system_prompt": "",
        }
        if agent_id is not None:
            profile = AgentService(self.db).get_agent(user_id, agent_id)
        config.update(
            SIGHT_PROVIDER=profile["provider"],
            SIGHT_MODEL=profile["model"],
            SIGHT_INSTRUCTIONS=profile["system_prompt"],
        )
        if mode == "ai" and not ai_available(config):
            key = PROVIDER_KEYS.get(config["SIGHT_PROVIDER"])
            raise DigestUnavailableError(
                f"AI 摘要尚未配置，请设置 {key} 或使用订阅摘要模式"
                if key
                else "SIGHT_PROVIDER 仅支持 deepseek 或 dashscope"
            )
        saved_sources = SourceService(self.db).list_sources(user_id) if user_id and not demo else []
        by_url = {source["url"]: source for source in saved_sources}
        sources = (
            [{"id": None, "name": "示例", "url": "demo"}]
            if demo
            else [by_url.get(url, {"id": None, "name": url, "url": url}) for url in urls]
        )
        task = create_task(
            user_id, requirement, {"limit": limit, "mode": mode, "demo": demo}, profile, sources
        )
        self.release_for_inference()
        generation = await generate_digest(task, config)
        if user_id is not None:
            return DigestService(self.db).save_digest(user_id, generation)
        return generation_to_vo(generation)
