import requests  # 导入 requests，用来请求 BOSS 的城市数据接口


CITY_API_URL = "https://www.zhipin.com/wapi/zpCommon/data/city.json"  # 定义 BOSS 城市数据接口地址


CITY_CODE_CACHE = {}  # 定义城市代码缓存，避免同一个城市重复查找


CITY_NAMES_CACHE = []  # 定义城市名缓存，供岗位解析时提纯城市字段使用


def normalize_city_name(city_name: str) -> str:  # 定义函数：标准化用户输入的城市名
    name = city_name.strip()  # 去掉城市名前后的空格

    if name.endswith("市"):  # 如果用户输入的是“北京市”“深圳市”这种形式
        name = name[:-1]  # 去掉最后的“市”字

    return name  # 返回标准化后的城市名


def fetch_city_items() -> list[dict]:  # 定义函数：从 BOSS 接口获取扁平化城市列表
    response = requests.get(CITY_API_URL, timeout=10)  # 请求 BOSS 城市数据接口，最多等待 10 秒

    response.raise_for_status()  # 如果 HTTP 状态码不是 2xx，就抛出异常

    data = response.json()  # 把接口响应解析成 JSON 字典

    city_list = data.get("zpData", {}).get("cityList", [])  # 从响应里取出城市分组列表

    city_items = []  # 准备一个列表，用来保存所有城市项

    for province in city_list:  # 遍历每一个省份或城市分组
        sub_cities = province.get("subLevelModelList", [])  # 取出当前分组下的城市列表

        for city in sub_cities:  # 遍历当前分组下的每一个城市
            city_items.append(city)  # 把城市项加入扁平列表

    return city_items  # 返回扁平化城市列表


def get_all_city_names() -> list[str]:  # 定义函数：获取所有 BOSS 城市名
    global CITY_NAMES_CACHE  # 声明使用全局城市名缓存

    if CITY_NAMES_CACHE:  # 如果城市名缓存已经有数据
        return CITY_NAMES_CACHE  # 直接返回缓存，避免重复请求接口

    city_items = fetch_city_items()  # 从 BOSS 接口获取城市项列表

    city_names = []  # 准备一个列表，用来保存城市名

    for city in city_items:  # 遍历每一个城市项
        name = str(city.get("name", "")).strip()  # 取出城市名并去掉首尾空格

        if name:  # 如果城市名不是空字符串
            city_names.append(name)  # 把城市名加入列表

    CITY_NAMES_CACHE = sorted(city_names, key=len, reverse=True)  # 按城市名长度倒序缓存，避免短名称先误匹配

    return CITY_NAMES_CACHE  # 返回城市名列表


def get_city_code(city_name: str) -> str:  # 定义函数：根据城市名获取 BOSS 城市代码
    normalized_name = normalize_city_name(city_name)  # 先标准化城市名

    if not normalized_name:  # 如果标准化后城市名为空
        raise ValueError("城市名不能为空")  # 抛出明确错误

    if normalized_name in CITY_CODE_CACHE:  # 如果缓存里已经有这个城市
        return CITY_CODE_CACHE[normalized_name]  # 直接返回缓存里的城市代码

    city_items = fetch_city_items()  # 从 BOSS 接口获取城市项列表

    for city in city_items:  # 遍历每一个城市项
        boss_city_name = str(city.get("name", "")).strip()  # 取出 BOSS 返回的城市名

        boss_city_code = str(city.get("code", "")).strip()  # 取出 BOSS 返回的城市代码

        if boss_city_name == normalized_name:  # 如果 BOSS 城市名和用户输入匹配
            CITY_CODE_CACHE[normalized_name] = boss_city_code  # 把结果写入缓存

            return boss_city_code  # 返回城市代码

    raise ValueError(f"没有找到 BOSS 城市代码: {city_name}")  # 如果遍历完都没找到，就抛出明确错误