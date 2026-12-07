from agentscope.credential import DashScopeCredential, DeepSeekCredential
from agentscope.model import DashScopeChatModel, DeepSeekChatModel

PROVIDER_KEYS = {"dashscope": "DASHSCOPE_API_KEY", "deepseek": "DEEPSEEK_API_KEY"}


def ai_available(config: dict) -> bool:
    return bool(config.get(PROVIDER_KEYS.get(config["SIGHT_PROVIDER"], "")))


def create_model(config: dict):
    if config["SIGHT_PROVIDER"] == "deepseek":
        model = DeepSeekChatModel(
            credential=DeepSeekCredential(api_key=config["DEEPSEEK_API_KEY"]),
            model=config["SIGHT_MODEL"],
            parameters=DeepSeekChatModel.Parameters(temperature=0.2, max_tokens=6000),
            stream=False,
            max_retries=1,
            client_kwargs={"timeout": 40},
        )
    elif config["SIGHT_PROVIDER"] == "dashscope":
        model = DashScopeChatModel(
            credential=DashScopeCredential(api_key=config["DASHSCOPE_API_KEY"]),
            model=config["SIGHT_MODEL"],
            parameters=DashScopeChatModel.Parameters(temperature=0.2, max_tokens=6000),
            stream=False,
            max_retries=1,
            client_kwargs={"timeout": 40},
        )
    else:
        raise ValueError("SIGHT_PROVIDER 仅支持 deepseek 或 dashscope")
    return model
