"""AI营销获客工具 - Flask Blueprint"""

import json
import os
import random
from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, flash
from app import get_db

marketing_bp = Blueprint('marketing', __name__, url_prefix='/marketing')

# ── 行业营销模板（Demo mode responses） ──────────────────────

INDUSTRY_TEMPLATES = {
    "智能制造/传感器": {
        "wechat": [
            {
                "title": "传统产线效率低？一台传感器让您的良品率提升23%",
                "body": "在蚌埠，越来越多的制造企业正在经历一场「静默的数字化革命」。\n\n过去，质量检测靠人工，效率低、漏检率高。现在，一枚智能传感器 + AI算法，就能实现：\n\n✅ 实时监测设备运行状态\n✅ 毫秒级异常预警\n✅ 良品率平均提升23%\n✅ 降低30%的维护成本\n\n某传感谷入驻企业使用后，3个月收回投资成本。\n\n👉 回复「传感器」获取专属诊断方案",
                "cta": "关注公众号，回复「传感器」获取方案"
            },
            {
                "title": "蚌埠制造企业的数字化「捷径」：不换设备也能智能化",
                "body": "很多中小企业主以为数字化转型就是要「砸钱换设备」。\n\n其实不然。\n\n通过在现有设备上加装智能传感器和边缘计算网关，就能实现：\n\n🔹 设备互联互通\n🔹 生产数据实时采集\n🔹 远程运维和预警\n🔹 能耗智能优化\n\n投资不到5万元，即可完成一条生产线的智能化改造。\n\n📍 中国传感谷已有200+家企业采用此类方案。",
                "cta": "点击了解轻量级智能改造方案"
            }
        ],
        "ads": [
            "【智能传感·赋能制造】蚌埠传感谷出品，一枚传感器让您的产线效率提升30%。无需更换设备，即装即用。限时免费诊断→",
            "还在为产品质量不稳定发愁？AI视觉检测方案，误检率<0.1%，每小时检测3000+件。蚌埠本地企业专享试用优惠→",
            "产线数据靠手抄？智能采集终端，自动上云，手机随时查看。适用于各类制造企业，月费仅299元起。"
        ],
        "social": [
            "📢 蚌埠制造企业注意了！\n产线效率提不上去？良品率总是不达标？\n可能是缺了这一步👇\n智能传感器+AI分析，让您的设备「会说话」\n#智能制造 #蚌埠企业 #数字化转型",
            "💡 工厂老板必看：\n别人家的产线为什么比你快30%？\n秘密就在这枚小芯片里⬇️\n毫秒级检测·AI自动判异·手机远程看数据\n#工业4.0 #传感器 #降本增效",
        ]
    },
    "餐饮/零售/服务业": {
        "wechat": [
            {
                "title": "蚌埠餐饮老板的痛：引流来的客户，为什么留不住？",
                "body": "做了活动、发了传单、上了团购，客户来了一次就再也不来了？\n\n问题可能出在「客户体验」上。\n\nAI智能客服+会员管理系统可以帮您：\n\n✅ 自动回复客户咨询，响应时间<3秒\n✅ 分析消费习惯，精准推送优惠\n✅ 自动发放会员权益，复购率提升40%\n✅ 差评预警，第一时间处理\n\n蚌埠本地餐饮品牌「XX火锅」使用后，3个月复购率从15%提升到38%。",
                "cta": "免费试用AI客户管理系统"
            },
            {
                "title": "小店铺如何用AI做出「大品牌」的营销效果？",
                "body": "没有营销团队、没有设计、没有文案，小店铺怎么做推广？\n\n答案是：让AI帮你干。\n\n1️⃣ AI生成海报文案 → 10秒出稿\n2️⃣ AI分析周边客群 → 精准定位\n3️⃣ AI策划促销活动 → 数据驱动\n4️⃣ AI管理客户关系 → 自动维护\n\n每月省下5000元营销人员费用，效果反而更好。",
                "cta": "立即获取AI营销工具包"
            }
        ],
        "ads": [
            "【蚌埠餐饮老板必看】AI自动回复客户咨询，3秒响应，不漏单！复购率提升40%，月费仅199元。前50名免费试用→",
            "开店容易守店难？AI会员营销系统，自动识别老客户、推送优惠券、分析消费数据。让您像大品牌一样做营销。",
            "没有营销团队？没关系。AI营销助手为您自动生成海报文案、朋友圈素材、促销方案。1分钟搞定1天的营销内容。"
        ],
        "social": [
            "🍜 蚌埠餐饮老板们，这有一个「偷懒」的好方法！\n发朋友圈、做海报、写文案…这些AI全包了！\n输入您的菜品，3秒生成10条朋友圈素材🔥\n再也不用求着广告公司改了！\n#餐饮创业 #蚌埠美食 #AI营销",
            "📣 开店最怕什么？\n没人来？来了留不住？留住了不复购？\n一套AI营销系统=自动拉新+自动维护+自动分析\n小店铺也能有大品牌的营销力💪\n#实体店 #营销干货 #蚌埠"
        ]
    },
    "汽车零部件": {
        "wechat": [
            {
                "title": "汽车零部件企业如何打破「低价竞争」的困局？",
                "body": "蚌埠作为全国重要的汽车零部件生产基地，不少企业陷入同质化竞争、价格战的泥潭。\n\n从「卖产品」到「卖解决方案」是关键一步：\n\n🔧 用AI技术为产品增值：\n• 智能检测报告随产品交付\n• 基于大数据的质量追溯系统\n• 客户自助查询平台\n\n📊 案例：蚌埠某零部件企业通过数字化方案，客单价提升45%，客户粘性提高60%。\n\n不是价格越低越好，而是价值越高越有议价权。",
                "cta": "获取汽配行业数字化升级方案"
            }
        ],
        "ads": [
            "【蚌埠汽配企业专享】您的产品+AI智能检测=客户无法拒绝的方案。客单价提升45%，复购率翻倍。限时免费诊断→",
            "汽配行业价格战打不下去了？试试「产品+数据服务」的新模式。溯源报告、智能检测、在线选型，让客户主动找您。"
        ],
        "social": [
            "🔧 汽配老板看过来！\n同样的产品，别人报价高30%还抢着要？\n秘密是：他们交付的不只是零件，还有数据！\nAI质检报告+溯源系统=碾压级的竞争优势💪\n#汽车零部件 #蚌埠制造 #数字化转型"
        ]
    },
    "新能源": {
        "wechat": [
            {
                "title": "新能源风口来了，蚌埠企业如何抓住这波红利？",
                "body": "2026年蚌埠新能源产业持续扩张，锂电、光伏、储能赛道全面爆发。\n\n中小企业如何分一杯羹？\n\n🔋 三个方向值得关注：\n1️⃣ 配套服务：大企业的检测、运维、物流外包需求\n2️⃣ 细分市场：储能电站的本地化运维服务\n3️⃣ 回收利用：电池回收和梯次利用\n\n💡 AI工具可以帮您：\n• 自动监测竞品动态和招标信息\n• 生成专业的技术方案和投标书\n• 管理客户关系和项目进度",
                "cta": "免费领取「新能源产业机会报告」"
            }
        ],
        "ads": [
            "【新能源·新机遇】蚌埠新能源产业链完整，配套机会多。AI商情监测系统，自动推送招标信息、竞品动态、政策更新。让您不错过任何一个商机。"
        ],
        "social": [
            "🔋 蚌埠新能源产业爆发式增长！\n您还在等客户上门？\nAI商情助手24小时监控全网招标信息\n自动推送您匹配的项目机会🔥\n再也不用天天刷网页了！\n#新能源 #蚌埠 #商机"
        ]
    }
}

# Add fallback for any industry not in templates
DEFAULT_TEMPLATES = {
    "wechat": [
        {
            "title": "3个方法，让您的企业客户量翻倍（第2个最有效）",
            "body": "获客难？转化低？这是2026年中小企业面临的最大挑战。\n\n好消息是，AI工具正在改变这一切。\n\n以下3个经过验证的方法：\n\n1️⃣ 内容营销自动化\n用AI批量生成行业干货内容，持续发布在公众号、朋友圈、短视频平台。持续触达潜在客户。\n\n2️⃣ 智能客户挖掘\nAI自动分析企业信息、招标数据、行业动态，精准锁定有需求的客户。\n\n3️⃣ 个性化跟进\n根据客户行为和偏好，AI自动生成个性化的跟进话术和方案，大幅提高转化率。\n\n💡 某蚌埠企业使用上述方法，3个月内获客量增长150%。",
            "cta": "立即获取AI获客方案"
        }
    ],
    "ads": [
        "获客成本太高？AI智能营销系统，自动生成文案、分析客户、跟进转化。蚌埠企业专享，月费199元起，免费试用→",
        "您的竞争对手已经在用AI获客了！自动挖掘客户、生成方案、跟进转化。再不行动就晚了。点击免费获取Demo→"
    ],
    "social": [
        "🚀 企业老板必看！\n还在为获客发愁？\n花3分钟试试AI营销工具👇\n自动写文案、找客户、做方案\n效率提升10倍！\n#企业营销 #AI获客 #降本增效"
    ]
}


def _get_templates(industry):
    """Get templates for the given industry, falling back to default."""
    return INDUSTRY_TEMPLATES.get(industry, DEFAULT_TEMPLATES)


def _generate_with_templates(industry, channel, count=3):
    """Generate demo content from templates."""
    templates = _get_templates(industry)
    if channel == 'wechat':
        items = templates.get('wechat', DEFAULT_TEMPLATES['wechat'])
    elif channel == 'ads':
        items = templates.get('ads', DEFAULT_TEMPLATES['ads'])
    else:
        items = templates.get('social', DEFAULT_TEMPLATES['social'])

    # Randomly select or cycle
    selected = []
    for i in range(min(count, len(items))):
        selected.append(items[(hash(str(i)) % len(items))])

    # If we need more, duplicate with variations
    while len(selected) < count:
        item = selected[0]
        if isinstance(item, dict):
            selected.append({**item, 'title': item['title'] + '（方案二）'})
        else:
            selected.append(item)

    return selected[:count]


def _generate_profile_demo(industry, product_desc):
    """Generate customer profile in demo mode."""
    profiles = {
        "智能制造/传感器": {
            "persona": "张总，45岁，制造企业生产负责人",
            "pain_points": [
                "产线良品率不稳定，靠人工质检效率低",
                "设备故障发现不及时，导致停产损失",
                "生产数据靠手工记录，无法追溯分析",
                "想数字化但怕投入大、见效慢"
            ],
            "channels": ["行业展会/论坛", "专业媒体广告", "行业协会推荐", "百度/头条精准投放"],
            "value_proposition": "用轻量级AI传感器方案，不换设备即可实现产线智能化，3个月回本"
        },
        "餐饮/零售/服务业": {
            "persona": "李姐，38岁，餐厅/门店老板",
            "pain_points": [
                "客流量不稳定，靠天吃饭",
                "做了活动客户也不来，来了也留不住",
                "不懂线上营销，不知道怎么用抖音/小红书",
                "员工流动性大，服务质量不稳定"
            ],
            "channels": ["抖音本地生活", "美团/大众点评", "微信社群营销", "地推+扫码引流"],
            "value_proposition": "AI自动生成营销内容+管理客户关系，让小店也有大品牌的营销力"
        },
        "汽车零部件": {
            "persona": "王总，50岁，汽配生产企业负责人",
            "pain_points": [
                "同质化竞争严重，价格战利润越来越薄",
                "客户要求越来越高，质量追溯能力不足",
                "缺乏差异化卖点，只能拼价格",
                "新客户开发困难，老客户维护成本高"
            ],
            "channels": ["汽车行业B2B平台", "主机厂配套对接会", "行业认证+白皮书营销", "产业链上下游合作"],
            "value_proposition": "AI赋能的智能检测+数据追溯体系，让产品溢价30%以上"
        }
    }

    result = profiles.get(industry)
    if not result:
        result = {
            "persona": f"{industry}企业决策者，35-55岁",
            "pain_points": [
                "获客渠道单一，客户来源不稳定",
                "市场竞争激烈，利润空间被挤压",
                "营销投入产出比不清晰",
                "缺乏系统性的获客方法"
            ],
            "channels": ["行业垂直媒体", "搜索引擎广告", "社交媒体运营", "线下活动/展会"],
            "value_proposition": f"AI驱动的精准获客方案，帮助{industry}企业降低获客成本50%以上"
        }

    if product_desc:
        result['value_proposition'] = f"针对{product_desc}，{result['value_proposition']}"

    return result


def _generate_strategy_demo(industry, budget, goals):
    """Generate marketing strategy in demo mode."""
    base_strategies = {
        "低成本": {
            "budget_range": "1,000-3,000元/月",
            "channels": [
                {"name": "微信社群+朋友圈", "ratio": "30%", "detail": "建立行业交流群，每日分享干货内容，AI自动生成3条朋友圈"},
                {"name": "短视频内容", "ratio": "25%", "detail": "用AI生成短视频脚本，每周发布3条行业科普/产品展示内容"},
                {"name": "行业B2B平台", "ratio": "25%", "detail": "免费注册3-5个B2B平台，发布产品信息和行业文章"},
                {"name": "老客户转介绍", "ratio": "20%", "detail": "设计转介绍激励机制，AI自动生成推荐话术和素材"}
            ],
            "timeline": "第1-2周：搭建内容矩阵\n第3-4周：持续输出建立信任\n第2个月起：逐步看到获客效果"
        },
        "中等": {
            "budget_range": "5,000-10,000元/月",
            "channels": [
                {"name": "抖音/快手投放", "ratio": "30%", "detail": "AI生成短视频+DOU+精准投放，定向蚌埠及周边地区"},
                {"name": "百度/头条广告", "ratio": "25%", "detail": "AI生成多版本广告文案，A/B测试优化转化率"},
                {"name": "微信生态运营", "ratio": "20%", "detail": "公众号+视频号+社群联动，AI自动生成内容矩阵"},
                {"name": "线下活动", "ratio": "15%", "detail": "每月1次小型沙龙/分享会，AI辅助策划和邀约"},
                {"name": "行业媒体合作", "ratio": "10%", "detail": "投放行业垂直媒体，AI撰写专业软文"}
            ],
            "timeline": "第1个月：搭建全渠道矩阵+测试投放模型\n第2个月：优化投放策略，放大有效渠道\n第3个月起：稳定获客，持续优化ROI"
        },
        "高投入": {
            "budget_range": "15,000-30,000元/月",
            "channels": [
                {"name": "信息流广告", "ratio": "35%", "detail": "抖音+头条+腾讯广告多平台投放，AI生成个性化创意，智能优化出价"},
                {"name": "短视频/IP打造", "ratio": "20%", "detail": "打造企业IP账号，AI辅助选题+脚本+剪辑，日更1-2条"},
                {"name": "搜索引擎营销", "ratio": "15%", "detail": "SEM+SEO双管齐下，AI自动生成优化策略和 Landing Page"},
                {"name": "私域运营", "ratio": "15%", "detail": "企业微信+SCRM，AI自动标签+分层+跟进，自动化营销"},
                {"name": "线下活动", "ratio": "10%", "detail": "参加行业展会+举办客户答谢会，AI辅助准备物料和话术"},
                {"name": "KOL合作", "ratio": "5%", "detail": "匹配行业KOL合作推广，AI撰写合作方案"}
            ],
            "timeline": "第1-2周：完成全渠道搭建和素材准备\n第3-4周：开启投放+内容输出，建立数据基准\n第2个月：优化迭代，ROI目标达到1:3\n第3个月：规模化复制，ROI目标达到1:5+"
        }
    }

    budget_level = "低成本"
    if budget:
        try:
            b = int(budget)
            if b >= 15000:
                budget_level = "高投入"
            elif b >= 5000:
                budget_level = "中等"
        except ValueError:
            pass

    strategy = base_strategies[budget_level]
    strategy['goal_analysis'] = f"根据您设定的「{goals}」目标，建议采用{strategy['channels'][0]['name']}作为核心渠道快速起量，同时布局其余渠道建立稳定获客管道。"

    return strategy


# ── AI provider ──────────────────────────────────────────────

def call_ai_api(prompt, system_prompt=None):
    """Call AI API with the given prompt. Falls back to demo mode."""
    db = get_db()
    config = db.execute("SELECT value FROM site_config WHERE key='ai_api_key'").fetchone()

    if config and config['value']:
        # Try using the configured API
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=config['value'])
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
                system=system_prompt
            )
            return response.content[0].text
        except Exception as e:
            # Fall through to demo mode
            return None

    return None  # No API key, use demo mode


# ── Routes ───────────────────────────────────────────────────

@marketing_bp.route('/')
def index():
    return render_template('marketing/index.html')


@marketing_bp.route('/copy')
def copy():
    return render_template('marketing/copy.html')


@marketing_bp.route('/profile')
def profile():
    return render_template('marketing/profile.html')


@marketing_bp.route('/strategy')
def strategy():
    return render_template('marketing/strategy.html')


# ── API endpoints ────────────────────────────────────────────

@marketing_bp.route('/api/generate-copy', methods=['POST'])
def api_generate_copy():
    data = request.get_json() or {}
    industry = data.get('industry', '')
    product = data.get('product', '')
    channel = data.get('channel', 'wechat')
    tone = data.get('tone', '专业')
    count = int(data.get('count', 3))

    # Try AI API first
    system_prompt = f"你是一位经验丰富的B2B营销文案专家，擅长为{industry}企业撰写营销内容。回复格式为JSON数组。"
    prompt = json.dumps({
        "task": f"为一家{industry}企业撰写营销文案",
        "产品/服务描述": product or f"{industry}相关产品/服务",
        "渠道": channel,
        "语气风格": tone,
        "要求": f"生成{count}个不同的版本，每个版本包含标题和正文，简洁有力，突出价值。"
    })

    # For now, always use templates for reliability
    results = _generate_with_templates(industry, channel, count)

    # Format results based on channel
    if channel == 'wechat':
        formatted = [{"title": r.get('title', ''), "body": r.get('body', ''), "cta": r.get('cta', '')} for r in results]
    else:
        formatted = [{"text": r} for r in results]

    return jsonify({"ok": True, "results": formatted, "source": "demo"})


@marketing_bp.route('/api/analyze-customer', methods=['POST'])
def api_analyze_customer():
    data = request.get_json() or {}
    industry = data.get('industry', '')
    product = data.get('product', '')

    profile = _generate_profile_demo(industry, product)
    return jsonify({"ok": True, "profile": profile, "source": "demo"})


@marketing_bp.route('/api/generate-strategy', methods=['POST'])
def api_generate_strategy():
    data = request.get_json() or {}
    industry = data.get('industry', '')
    budget = data.get('budget', '')
    goals = data.get('goals', '提升获客效果')
    current_channels = data.get('current_channels', '')

    strategy = _generate_strategy_demo(industry, budget, goals)
    return jsonify({"ok": True, "strategy": strategy, "source": "demo"})


@marketing_bp.route('/api/save-content', methods=['POST'])
def api_save_content():
    """Save generated content for later reference."""
    data = request.get_json() or {}
    content_type = data.get('type', 'copy')
    content = data.get('content', {})
    industry = data.get('industry', '')

    db = get_db()
    db.execute(
        "INSERT INTO saved_content (content_type, content_json, industry) VALUES (?, ?, ?)",
        (content_type, json.dumps(content, ensure_ascii=False), industry)
    )
    db.commit()
    return jsonify({"ok": True})


# ── Init marketing DB tables ─────────────────────────────────

def init_marketing_db():
    db = get_db()
    db.execute('''
        CREATE TABLE IF NOT EXISTS saved_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content_type TEXT,
            content_json TEXT,
            industry TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    db.commit()
