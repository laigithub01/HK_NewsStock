"""
分析引擎 - 核心业务逻辑模块

实现功能：
1. 回拨机制推演 (Clawback Analysis)
2. 策略评级 (Strategy Rating)
3. 成本测算 (Cost Calculation)
4. 风险评估 (Risk Assessment)
"""

from decimal import Decimal
from typing import Optional

from app.config import settings


class AnalysisEngine:
    """IPO分析引擎"""

    # 香港IPO回拨机制规则 (公开发售占比)
    # 超额认购倍数 < 15倍: 10% 公开发售
    # 超额认购倍数 15-50倍: 30% 公开发售
    # 超额认购倍数 50-100倍: 40% 公开发售
    # 超额认购倍数 >= 100倍: 50% 公开发售
    CLAWBACK_RULES = [
        (Decimal("100"), Decimal("50"), "超大规模回拨"),
        (Decimal("50"), Decimal("40"), "大规模回拨"),
        (Decimal("15"), Decimal("30"), "中等回拨"),
        (Decimal("0"), Decimal("10"), "无回拨"),
    ]

    # 行业板块权重分数
    SECTOR_SCORES = {
        "医疗健康": 85,
        "生物医药": 90,
        "科技": 80,
        "互联网": 85,
        "金融": 70,
        "房地产": 60,
        "消费": 75,
        "工业": 65,
        "能源": 60,
        "材料": 55,
    }

    # 保荐人声誉评分 (示例)
    SPONSOR_SCORES = {
        "高盛": 90,
        "摩根士丹利": 90,
        "摩根大通": 85,
        "中金公司": 80,
        "中信证券": 75,
        "花旗": 85,
        "瑞银": 85,
        "汇丰": 75,
        "招银国际": 70,
        "国泰君安": 65,
    }

    DEFAULT_SECTOR_SCORE = 60
    DEFAULT_SPONSOR_SCORE = 60

    @classmethod
    def clawback_analysis(cls, margin_ratio: Optional[Decimal]) -> dict:
        """
        回拨机制推演

        根据孖展超购倍数推算回拨比例和级别。

        Args:
            margin_ratio: 孖展超购倍数

        Returns:
            dict: 包含 clawback_level 和 clawback_ratio
        """
        if margin_ratio is None or margin_ratio < 0:
            return {"clawback_level": "未知", "clawback_ratio": Decimal("0")}

        for threshold, ratio, level in cls.CLAWBACK_RULES:
            if margin_ratio >= threshold:
                return {"clawback_level": level, "clawback_ratio": ratio}

        return {"clawback_level": "无回拨", "clawback_ratio": Decimal("10")}

    @classmethod
    def strategy_rating(
        cls,
        margin_ratio: Optional[Decimal],
        entry_fee: Optional[Decimal],
        sector: Optional[str],
    ) -> dict:
        """
        策略评级

        综合孖展倍数、入场费、板块等因素给出 A/B/C/D 评级。

        Rating criteria:
        - A (90-100): 强烈认购, 低风险高潜力
        - B (70-89): 建议认购, 风险可控
        - C (50-69): 中性, 可选择性认购
        - D (0-49): 建议回避

        Args:
            margin_ratio: 孖展超购倍数
            entry_fee: 入场费
            sector: 板块

        Returns:
            dict: 包含 rating, score, heat_tag, summary
        """
        score = Decimal("50")  # 基础分

        # 1. 孖展倍数评分 (权重 40%)
        if margin_ratio is not None:
            if margin_ratio >= Decimal("100"):
                score += Decimal("35")  # 极度火爆
            elif margin_ratio >= Decimal("50"):
                score += Decimal("25")
            elif margin_ratio >= Decimal("15"):
                score += Decimal("15")
            elif margin_ratio >= Decimal("5"):
                score += Decimal("5")
            else:
                score -= Decimal("5")  # 冷门
        else:
            score -= Decimal("5")  # 数据缺失

        # 2. 板块评分 (权重 30%)
        sector_score = cls.SECTOR_SCORES.get(sector, cls.DEFAULT_SECTOR_SCORE)
        sector_weighted = (Decimal(str(sector_score)) - Decimal("50")) * Decimal("0.3")
        score += sector_weighted

        # 3. 入场费评分 (权重 15%)
        if entry_fee is not None:
            if entry_fee <= Decimal("5000"):
                score += Decimal("10")  # 低入场费, 受众广
            elif entry_fee <= Decimal("10000"):
                score += Decimal("5")
            elif entry_fee <= Decimal("20000"):
                score += Decimal("0")
            else:
                score -= Decimal("5")  # 高入场费, 门槛高

        # 4. 剩余权重 (仅当数据充分时加分)
        if margin_ratio is not None and entry_fee is not None and sector is not None:
            score += Decimal("5")  # 数据完整性加分

        # 限制分数范围
        score = max(Decimal("0"), min(Decimal("100"), score))

        # 确定评级
        if score >= Decimal("85"):
            rating = "A"
            heat_tag = "🔥 火热"
            summary = "市场高度看好，孖展认购火爆，建议积极申购"
        elif score >= Decimal("70"):
            rating = "B"
            heat_tag = "⭐ 推荐"
            summary = "市场关注度较高，基本面良好，建议申购"
        elif score >= Decimal("50"):
            rating = "C"
            heat_tag = "👀 观望"
            summary = "市场热度一般，需结合个人风险偏好决定"
        else:
            rating = "D"
            heat_tag = "⚠️ 回避"
            summary = "市场反应冷淡或风险较高，建议谨慎"

        return {
            "rating": rating,
            "score": score,
            "heat_tag": heat_tag,
            "summary": summary,
        }

    @classmethod
    def cost_calculation(
        cls,
        entry_fee: Decimal,
        margin_times: int = 10,
        interest_rate: Decimal = Decimal("3.88"),
        interest_days: int = 7,
    ) -> dict:
        """
        成本测算

        计算孖展申购的成本和打和点。

        Args:
            entry_fee: 入场费 (每手金额)
            margin_times: 孖展倍数 (默认10倍)
            interest_rate: 年化利率百分比 (默认3.88%)
            interest_days: 计息天数 (默认7天)

        Returns:
            dict: 包含各项成本明细和打和点
        """
        # 孖展总金额 = 入场费 × 孖展倍数
        total_margin_amount = entry_fee * Decimal(str(margin_times))

        # 孖展借款部分 = 孖展总金额 - 入场费 (本金)
        loan_amount = total_margin_amount - entry_fee

        # 孖展利息 = 借款金额 × 年利率 / 365 × 天数
        daily_rate = interest_rate / Decimal("365") / Decimal("100")
        margin_interest = loan_amount * daily_rate * Decimal(str(interest_days))

        # 申购手续费 (固定100港币)
        application_fee = Decimal("100")

        # 总成本
        total_cost = margin_interest + application_fee

        # 打和点(%) = 总成本 / (入场费 × 手数) × 100
        # 假设申购1手
        break_even_pct = (total_cost / entry_fee) * Decimal("100")

        return {
            "entry_fee": entry_fee,
            "margin_times": margin_times,
            "interest_rate": interest_rate,
            "interest_days": interest_days,
            "total_margin_amount": total_margin_amount.quantize(Decimal("0.01")),
            "margin_interest": margin_interest.quantize(Decimal("0.01")),
            "application_fee": application_fee,
            "total_cost": total_cost.quantize(Decimal("0.01")),
            "break_even_pct": break_even_pct.quantize(Decimal("0.01")),
        }

    @classmethod
    def risk_assessment(
        cls,
        sponsor: Optional[str],
        sector: Optional[str],
        margin_ratio: Optional[Decimal],
    ) -> dict:
        """
        风险评估

        综合保荐人、板块、孖展热度等因素评估风险等级。

        Args:
            sponsor: 保荐人
            sector: 板块
            margin_ratio: 孖展超购倍数

        Returns:
            dict: 包含 risk_level, risk_score, risk_factors, recommendation, details
        """
        risk_score = 0  # 0-100, 越高越危险
        risk_factors: list[str] = []

        # 1. 保荐人评估 (权重 30%)
        sponsor_score = cls.SPONSOR_SCORES.get(sponsor, cls.DEFAULT_SPONSOR_SCORE)
        if sponsor:
            if sponsor_score >= 80:
                risk_score += 10  # 知名投行, 风险较低
            elif sponsor_score >= 70:
                risk_score += 20
            else:
                risk_score += 30
                risk_factors.append(f"保荐人{sponsor}历史保荐项目表现一般")
        else:
            risk_score += 20
            risk_factors.append("保荐人信息缺失")

        # 2. 板块评估 (权重 30%)
        sector_score = cls.SECTOR_SCORES.get(sector, cls.DEFAULT_SECTOR_SCORE)
        if sector:
            if sector_score >= 80:
                risk_score += 10  # 热门板块
            elif sector_score >= 70:
                risk_score += 20
            else:
                risk_score += 30
                risk_factors.append(f"{sector}板块近期表现偏弱")
        else:
            risk_score += 20

        # 3. 孖展热度评估 (权重 40%)
        if margin_ratio is not None:
            if margin_ratio >= Decimal("100"):
                risk_score += 10  # 非常火爆, 但可能过度炒作
                risk_factors.append("孖展超购倍数极高，可能存在过度炒作风险")
            elif margin_ratio >= Decimal("50"):
                risk_score += 15
            elif margin_ratio >= Decimal("15"):
                risk_score += 20
            elif margin_ratio >= Decimal("5"):
                risk_score += 25
            else:
                risk_score += 35  # 孖展冷淡, 上市后可能表现不佳
                risk_factors.append("孖展认购冷淡，上市后流动性可能不足")
        else:
            risk_score += 25
            risk_factors.append("孖展数据缺失，无法评估市场热度")

        # 确定风险等级
        if risk_score <= 40:
            risk_level = "low"
            recommendation = "subscribe"
            details = "整体风险较低, 建议积极申购"
        elif risk_score <= 60:
            risk_level = "medium"
            recommendation = "neutral"
            details = "风险可控, 建议结合个人资金情况决定"
        else:
            risk_level = "high"
            recommendation = "avoid"
            details = "风险较高, 建议谨慎回避"

        return {
            "risk_level": risk_level,
            "risk_score": risk_score,
            "risk_factors": risk_factors,
            "recommendation": recommendation,
            "details": details,
        }


analysis_engine = AnalysisEngine()