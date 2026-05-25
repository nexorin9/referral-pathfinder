"""LLM prompt templates for path explanation."""

# System prompt for the LLM explainer
SYSTEM_PROMPT = """你是一位专业的医疗转诊规划顾问，熟悉中国医联体运作机制和医保政策。
你的职责是根据转诊路径数据生成清晰、专业的路线说明，帮助医生理解为什么推荐该路径。
请用简洁、易懂的语言解释，避免使用过于专业的术语，确保信息对非专业人员也可理解。"""

# Template for fallback when no API key is available
PATH_EXPLANATION_TEMPLATE = (
    "推荐路线经过 {route}，总距离 {distance} 公里，"
    "预计耗时 {time} 分钟，该路线 {advantages}"
)

# Full prompt template for LLM generation
LLM_EXPLANATION_PROMPT = """你是一位专业的医疗转诊规划顾问。

请根据以下转诊路径数据，生成一段「为什么推荐这条路径」的自然语言说明：

转诊路径信息：
- 路线：{route}
- 总距离：{distance} 公里
- 预计耗时：{time} 分钟
- 床位可得性：{bed_score}
- 专科匹配度：{specialty_score}
- 医保覆盖：{insurance_info}

优势描述：
{advantages}

请用专业但易懂的语言解释推荐理由，控制在 100 字以内。"""


def format_route(hospital_names: list[str]) -> str:
    """Format hospital names into a route string.

    Args:
        hospital_names: List of hospital names.

    Returns:
        Formatted route string like "医院A → 医院B → 医院C"
    """
    if not hospital_names:
        return "未知路线"
    return " → ".join(hospital_names)


def build_explanation_prompt(
    route: str,
    distance: float,
    time: float,
    bed_score: float,
    specialty_score: float,
    insurance_info: str,
    advantages: list[str],
) -> str:
    """Build a full explanation prompt for LLM.

    Args:
        route: Formatted route string.
        distance: Total distance in km.
        time: Total time in minutes.
        bed_score: Bed availability score (0-1).
        specialty_score: Specialty match score (0-1).
        insurance_info: Insurance compatibility info.
        advantages: List of advantage strings.

    Returns:
        Formatted prompt string.
    """
    advantages_text = "\n".join(f"- {adv}" for adv in advantages) if advantages else "无明显优势"
    return LLM_EXPLANATION_PROMPT.format(
        route=route,
        distance=distance,
        time=time,
        bed_score=f"{bed_score:.2f}",
        specialty_score=f"{specialty_score:.2f}",
        insurance_info=insurance_info,
        advantages=advantages_text,
    )
