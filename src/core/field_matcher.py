"""
字段匹配引擎
根据网页字段属性智能匹配用户资料
"""

import re
import json
import os
from typing import Optional, Dict, List, Tuple
from pathlib import Path


class FieldMatcher:
    """字段匹配器"""

    def __init__(self, mappings_path: Optional[str] = None, custom_fields: Optional[Dict] = None):
        """
        初始化匹配器

        Args:
            mappings_path: 字段映射配置文件路径
            custom_fields: 自定义字段配置，格式 {"custom_0_微信号": {"name": "微信号", ...}}
        """
        if mappings_path is None:
            # 默认从 resources 目录加载
            base_dir = Path(__file__).parent.parent.parent
            mappings_path = base_dir / "resources" / "field_mappings.json"

        self.mappings = self._load_mappings(mappings_path)
        self.custom_fields = custom_fields or {}

    def _load_mappings(self, path) -> Dict:
        """加载字段映射配置"""
        path = Path(path)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        else:
            # 使用默认映射
            return self._get_default_mappings()

    def _get_default_mappings(self) -> Dict:
        """获取默认字段映射（仅预定义字段，不包含自定义字段）"""
        return {
            "personal.name": [
                "name", "realname", "real_name", "fullname", "full_name",
                "username", "姓名", "真实姓名", "名字", "您的姓名"
            ],
            "personal.gender": [
                "gender", "sex", "性别"
            ],
            "personal.birthday": [
                "birthday", "birth", "birthdate", "birth_date", "dob",
                "出生日期", "生日", "出生年月", "出生时间"
            ],
            "personal.idCard": [
                "idcard", "id_card", "idno", "id_no", "id_number", "idnumber",
                "identity", "identityno", "sfz", "身份证", "身份证号", "身份证号码", "证件号"
            ],
            "personal.phone": [
                "phone", "mobile", "tel", "telephone", "cellphone", "cell_phone",
                "手机", "电话", "手机号", "联系电话", "手机号码", "联系方式"
            ],
            "personal.email": [
                "email", "mail", "e-mail", "e_mail", "邮箱", "电子邮箱", "邮件"
            ],
            "personal.ethnicity": [
                "nation", "ethnic", "ethnicity", "nationality", "minzu", "mz",
                "民族", "族别"
            ],
            "personal.politicalStatus": [
                "political", "party", "politics", "politicalstatus", "zzmm",
                "政治面貌", "政治", "面貌"
            ],
            "personal.maritalStatus": [
                "marriage", "marry", "married", "marital", "婚姻", "婚姻状况"
            ],
            "personal.hometown": [
                "hometown", "native", "nativeplace", "native_place", "birthplace", "jiguan",
                "hukou", "huji", "hukousuozaidi",
                "籍贯", "户籍", "户籍所在地", "出生地", "户口所在地", "户口", "户籍地"
            ],
            "personal.address": [
                "address", "addr", "location", "地址", "现住址", "居住地址", "住址", "详细地址"
            ],
            "personal.postalCode": [
                "postcode", "zipcode", "zip_code", "postal", "邮编", "邮政编码"
            ],
            "education.degree": [
                "education", "degree", "xueli", "学历", "最高学历", "文化程度"
            ],
            "education.school": [
                "school", "university", "college", "academy", "学校", "毕业院校", "毕业学校"
            ],
            "education.major": [
                "major", "specialty", "profession", "zhuanye", "专业", "所学专业"
            ],
            "education.graduationDate": [
                "graduation", "graduate", "byrq", "毕业日期", "毕业时间", "毕业年月"
            ],
            "education.enrollmentDate": [
                "enrollment", "enroll", "admission", "rxrq", "入学日期", "入学时间", "入学年月", "入校时间"
            ],
            "work.company": [
                "company", "employer", "corp", "corporation", "公司", "工作单位", "单位名称"
            ],
            "work.position": [
                "position", "job", "title", "jobtitle", "job_title", "职位", "岗位", "职务"
            ],
            "emergency.contactName": [
                "emergency", "emergencycontact", "紧急联系人", "紧急联系人姓名"
            ],
            "emergency.contactPhone": [
                "emergencyphone", "emergencytel", "紧急联系人电话", "紧急联系电话"
            ],
            "files.avatar": [
                "photo", "avatar", "portrait", "headphoto", "照片", "证件照", "头像"
            ],
            "files.resume": [
                "resume", "cv", "curriculum", "简历", "个人简历"
            ],
            "files.idCardFront": [
                "idcard_front", "idcardfront", "front", "身份证正面", "人像面"
            ],
            "files.idCardBack": [
                "idcard_back", "idcardback", "back", "身份证背面", "国徽面"
            ]
            # 自定义字段不再硬编码，由用户在 profile.json 中配置
        }

    def set_custom_fields(self, custom_fields: Dict):
        """设置自定义字段配置"""
        self.custom_fields = custom_fields

    def match(self, field_info: Dict) -> Optional[str]:
        """
        匹配网页字段到资料字段

        Args:
            field_info: 网页字段信息，包含 name, id, label, placeholder, aria_label 等

        Returns:
            匹配到的资料字段路径，如 "personal.name"，未匹配返回 None

        匹配优先级：
        1. 自定义字段精确匹配（用户配置的关键词优先级最高）
        2. 预定义字段精确匹配
        3. 自定义字段包含匹配
        4. 预定义字段包含匹配
        """
        # 提取所有可能的标识符
        identifiers = self._extract_identifiers(field_info)

        # 第一轮：自定义字段精确匹配（用户配置的关键词优先级最高）
        # 自定义字段格式: {"custom_0_微信号": {"name": "微信号", "value": "xxx", "keywords": ["wechat", "weixin"]}}
        for field_key, field_data in self.custom_fields.items():
            if isinstance(field_data, dict):
                custom_name = field_data.get('name', '')
                if not custom_name:
                    continue

                # 构建匹配关键词列表：字段名称 + 用户配置的关键词
                match_keywords = [custom_name.lower()]

                # 用户可以在配置中添加额外的匹配关键词
                user_keywords = field_data.get('keywords', [])
                if isinstance(user_keywords, list):
                    match_keywords.extend([k.lower() for k in user_keywords if k])
                elif isinstance(user_keywords, str) and user_keywords:
                    # 支持逗号分隔的关键词字符串
                    match_keywords.extend([k.strip().lower() for k in user_keywords.split(',') if k.strip()])

                for identifier in identifiers:
                    identifier_lower = identifier.lower()
                    for keyword in match_keywords:
                        # 精确匹配
                        if identifier_lower == keyword:
                            return f"custom.{custom_name}"

        # 第二轮：精确匹配预定义字段
        for profile_path, keywords in self.mappings.items():
            for identifier in identifiers:
                identifier_lower = identifier.lower()
                for keyword in keywords:
                    keyword_lower = keyword.lower()
                    if identifier_lower == keyword_lower:
                        return profile_path

        # 第三轮：自定义字段包含匹配
        for field_key, field_data in self.custom_fields.items():
            if isinstance(field_data, dict):
                custom_name = field_data.get('name', '')
                if not custom_name:
                    continue

                match_keywords = [custom_name.lower()]
                user_keywords = field_data.get('keywords', [])
                if isinstance(user_keywords, list):
                    match_keywords.extend([k.lower() for k in user_keywords if k])
                elif isinstance(user_keywords, str) and user_keywords:
                    match_keywords.extend([k.strip().lower() for k in user_keywords.split(',') if k.strip()])

                for identifier in identifiers:
                    identifier_lower = identifier.lower()
                    for keyword in match_keywords:
                        # 包含匹配（如"微信号"匹配"请输入微信号"）
                        if len(keyword) >= 2 and (keyword in identifier_lower or identifier_lower in keyword):
                            return f"custom.{custom_name}"

        # 第四轮：完整包含匹配预定义字段（只匹配较长的中文关键词，避免误匹配）
        for profile_path, keywords in self.mappings.items():
            for identifier in identifiers:
                identifier_lower = identifier.lower()
                for keyword in keywords:
                    keyword_lower = keyword.lower()
                    # 中文关键词至少3个字符，英文关键词至少4个字符
                    min_len = 3 if any('\u4e00' <= c <= '\u9fff' for c in keyword) else 4
                    if len(keyword_lower) >= min_len and keyword_lower in identifier_lower:
                        return profile_path

        return None

    def _extract_identifiers(self, field_info: Dict) -> List[str]:
        """提取字段的所有标识符"""
        identifiers = []

        # 按优先级提取
        for key in ['name', 'id', 'label', 'placeholder', 'aria_label', 'class']:
            value = field_info.get(key, "")
            if value:
                identifiers.append(value)
                # 分割驼峰和下划线命名
                identifiers.extend(self._split_identifier(value))

        return identifiers

    def _split_identifier(self, identifier: str) -> List[str]:
        """分割标识符"""
        parts = []

        # 分割下划线
        parts.extend(identifier.split('_'))

        # 分割驼峰
        camel_parts = re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?=[A-Z]|$)', identifier)
        parts.extend(camel_parts)

        # 分割中文
        chinese_parts = re.findall(r'[\u4e00-\u9fff]+', identifier)
        parts.extend(chinese_parts)

        return [p for p in parts if p and len(p) > 1]

    def get_value_mapping(self, profile_path: str) -> Dict[str, List[str]]:
        """
        获取下拉选择值的映射

        Args:
            profile_path: 资料字段路径

        Returns:
            值映射字典，如 {"男": ["男", "male", "M", "1"], ...}
        """
        value_mappings = {
            "personal.gender": {
                "男": ["男", "男性", "male", "M", "1", "man"],
                "女": ["女", "女性", "female", "F", "2", "woman"]
            },
            "personal.ethnicity": {
                "汉族": ["汉族", "汉", "Han"],
                "满族": ["满族", "满"],
                "蒙古族": ["蒙古族", "蒙古"],
                "回族": ["回族", "回"],
                "藏族": ["藏族", "藏"],
                "维吾尔族": ["维吾尔族", "维吾尔"],
                "苗族": ["苗族", "苗"],
                "彝族": ["彝族", "彝"],
                "壮族": ["壮族", "壮"],
                "布依族": ["布依族", "布依"],
                "朝鲜族": ["朝鲜族", "朝鲜"],
                "侗族": ["侗族", "侗"],
                "瑶族": ["瑶族", "瑶"],
                "白族": ["白族", "白"],
                "土家族": ["土家族", "土家"],
                "哈尼族": ["哈尼族", "哈尼"],
                "哈萨克族": ["哈萨克族", "哈萨克"],
                "傣族": ["傣族", "傣"],
                "黎族": ["黎族", "黎"],
                "傈僳族": ["傈僳族", "傈僳"],
                "佤族": ["佤族", "佤"],
                "畲族": ["畲族", "畲"],
                "高山族": ["高山族", "高山"],
                "拉祜族": ["拉祜族", "拉祜"],
                "水族": ["水族", "水"],
                "东乡族": ["东乡族", "东乡"],
                "纳西族": ["纳西族", "纳西"],
                "景颇族": ["景颇族", "景颇"],
                "柯尔克孜族": ["柯尔克孜族", "柯尔克孜"],
                "土族": ["土族", "土"],
                "达斡尔族": ["达斡尔族", "达斡尔"],
                "仫佬族": ["仫佬族", "仫佬"],
                "羌族": ["羌族", "羌"],
                "布朗族": ["布朗族", "布朗"],
                "撒拉族": ["撒拉族", "撒拉"],
                "毛南族": ["毛南族", "毛南"],
                "仡佬族": ["仡佬族", "仡佬"],
                "锡伯族": ["锡伯族", "锡伯"],
                "阿昌族": ["阿昌族", "阿昌"],
                "普米族": ["普米族", "普米"],
                "塔吉克族": ["塔吉克族", "塔吉克"],
                "怒族": ["怒族", "怒"],
                "乌孜别克族": ["乌孜别克族", "乌孜别克"],
                "俄罗斯族": ["俄罗斯族", "俄罗斯"],
                "鄂温克族": ["鄂温克族", "鄂温克"],
                "德昂族": ["德昂族", "德昂"],
                "保安族": ["保安族", "保安"],
                "裕固族": ["裕固族", "裕固"],
                "京族": ["京族", "京"],
                "塔塔尔族": ["塔塔尔族", "塔塔尔"],
                "独龙族": ["独龙族", "独龙"],
                "鄂伦春族": ["鄂伦春族", "鄂伦春"],
                "赫哲族": ["赫哲族", "赫哲"],
                "门巴族": ["门巴族", "门巴"],
                "珞巴族": ["珞巴族", "珞巴"],
                "基诺族": ["基诺族", "基诺"]
            },
            "education.degree": {
                "博士": ["博士", "博士研究生", "PhD", "doctorate"],
                "硕士": ["硕士", "硕士研究生", "Master", "研究生"],
                "本科": ["本科", "大学本科", "Bachelor", "undergraduate", "大学"],
                "大专": ["大专", "专科", "高职", "college", "高职高专"],
                "高中": ["高中", "中专", "高中/中专", "职高", "技校"],
                "初中": ["初中", "初中及以下"]
            },
            "personal.politicalStatus": {
                "中共党员": ["中共党员", "党员", "共产党员", "中国共产党党员"],
                "中共预备党员": ["中共预备党员", "预备党员"],
                "共青团员": ["共青团员", "团员"],
                "民主党派": ["民主党派"],
                "群众": ["群众", "无党派", "无党派人士", "普通群众"]
            },
            "personal.maritalStatus": {
                "未婚": ["未婚", "single", "单身"],
                "已婚": ["已婚", "married", "已婚有子女", "已婚无子女"],
                "离异": ["离异", "divorced", "离婚"],
                "丧偶": ["丧偶", "widowed"]
            },
            "education.studyMode": {
                "全日制": ["全日制", "统招", "普通全日制", "普通高等教育"],
                "非全日制": ["非全日制", "在职"],
                "自学考试": ["自学考试", "自考"],
                "成人教育": ["成人教育", "成教", "成人高考"],
                "网络教育": ["网络教育", "远程教育"],
                "开放教育": ["开放教育", "电大", "国家开放大学"]
            }
        }

        return value_mappings.get(profile_path, {})

    def find_matching_option(self, profile_path: str, profile_value: str, options: List[str]) -> Optional[str]:
        """
        在下拉选项中查找匹配的值

        Args:
            profile_path: 资料字段路径
            profile_value: 资料中的值
            options: 下拉选项列表

        Returns:
            匹配的选项值，未找到返回 None
        """
        if not profile_value or not options:
            return None

        profile_value_clean = profile_value.strip()

        # 1. 精确匹配
        for option in options:
            if option.strip() == profile_value_clean:
                return option

        # 2. 忽略大小写精确匹配
        for option in options:
            if option.strip().lower() == profile_value_clean.lower():
                return option

        # 3. 使用值映射（用于性别、学历等特殊字段）
        value_mapping = self.get_value_mapping(profile_path)
        possible_values = value_mapping.get(profile_value_clean, [profile_value_clean])

        # 3.1 先尝试精确匹配映射值
        for option in options:
            option_clean = option.strip()
            option_lower = option_clean.lower()
            for pv in possible_values:
                pv_lower = pv.lower()
                if pv_lower == option_lower:
                    return option

        # 3.2 再尝试包含匹配，但要确保是最佳匹配
        # 收集所有可能的匹配，然后选择最佳的
        candidates = []
        for option in options:
            option_clean = option.strip()
            option_lower = option_clean.lower()
            for pv in possible_values:
                pv_lower = pv.lower()
                # 选项包含资料值（如"硕士研究生"包含"硕士"）
                if pv_lower in option_lower:
                    # 计算匹配度：资料值长度 / 选项长度，越大越精确
                    score = len(pv_lower) / len(option_lower) if len(option_lower) > 0 else 0
                    candidates.append((option, score, 'option_contains_value'))
                # 资料值包含选项（如"硕士"包含"硕"）
                elif option_lower in pv_lower:
                    score = len(option_lower) / len(pv_lower) if len(pv_lower) > 0 else 0
                    candidates.append((option, score, 'value_contains_option'))

        if candidates:
            # 按匹配度排序，选择最高的
            candidates.sort(key=lambda x: x[1], reverse=True)
            return candidates[0][0]

        # 4. 模糊包含匹配（资料值包含在选项中，或选项包含在资料值中）
        # 同样收集候选项并选择最佳匹配
        candidates = []
        for option in options:
            option_clean = option.strip()
            if len(option_clean) >= 2 and len(profile_value_clean) >= 2:
                option_lower = option_clean.lower()
                value_lower = profile_value_clean.lower()
                if value_lower in option_lower:
                    # 资料值在选项中，计算匹配度
                    score = len(value_lower) / len(option_lower)
                    candidates.append((option, score))
                elif option_lower in value_lower:
                    score = len(option_lower) / len(value_lower)
                    candidates.append((option, score))

        if candidates:
            candidates.sort(key=lambda x: x[1], reverse=True)
            return candidates[0][0]

        return None
