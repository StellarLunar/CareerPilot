#只负责 .env、AI 配置读取、密钥脱敏

import os  # 导入 os，用来优先读取系统环境变量

from api.db import PROJECT_ROOT  # 从数据库模块导入项目根目录，用来定位 .env 文件


ENV_PATH = PROJECT_ROOT / ".env"  # 拼出项目根目录下的 .env 配置文件路径

AI_API_KEY_NAMES = ("OPENAI_API_KEY", "LLM_API_KEY", "AI_API_KEY")  # 定义兼容 API Key 的环境变量名称

AI_BASE_URL_NAMES = ("OPENAI_BASE_URL", "LLM_BASE_URL", "AI_BASE_URL")  # 定义兼容 API Base URL 的环境变量名称

AI_MODEL_NAMES = ("OPENAI_MODEL", "LLM_MODEL", "AI_MODEL")  # 定义兼容模型名称的环境变量名称


def load_dotenv_values() -> dict[str, str]:  # 定义函数，用来读取项目根目录下的 .env 配置
    values = {}  # 创建字典，用来保存读取到的配置项

    if not ENV_PATH.exists():  # 判断 .env 文件是否不存在
        return values  # 如果 .env 不存在，返回空字典

    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():  # 按行读取 .env 文件内容
        text = line.strip()  # 去掉当前行首尾空白

        if not text or text.startswith("#"):  # 判断当前行是否为空或注释
            continue  # 跳过空行和注释行

        if "=" not in text:  # 判断当前行是否不包含等号
            continue  # 跳过不合法的配置行

        key, value = text.split("=", 1)  # 按第一个等号拆分配置键和值

        clean_key = key.strip()  # 清理配置键首尾空白

        clean_value = value.strip().strip('"').strip("'")  # 清理配置值首尾空白和引号

        if clean_key:  # 判断配置键是否不为空
            values[clean_key] = clean_value  # 保存配置键和值

    return values  # 返回读取到的 .env 配置字典


def get_config_value(*names: str) -> str:  # 定义函数，用来按多个兼容名称读取配置
    for name in names:  # 遍历每一个候选环境变量名称
        value = os.getenv(name)  # 优先从系统环境变量读取配置值

        if value:  # 判断系统环境变量里是否存在这个值
            return value.strip()  # 返回清理后的配置值

    dotenv_values = load_dotenv_values()  # 读取项目 .env 文件里的配置

    for name in names:  # 再次遍历每一个候选配置名称
        value = dotenv_values.get(name, "")  # 从 .env 字典里读取配置值

        if value:  # 判断 .env 里是否存在这个值
            return value.strip()  # 返回清理后的配置值

    return ""  # 如果所有来源都没有配置，就返回空字符串


def mask_secret(secret: str) -> str:  # 定义函数，用来对密钥做脱敏展示
    if not secret:  # 判断密钥是否为空
        return ""  # 返回空字符串

    if len(secret) <= 8:  # 判断密钥长度是否很短
        return "***"  # 返回固定脱敏占位

    return f"{secret[:4]}...{secret[-4:]}"  # 返回前四位和后四位，中间隐藏