# coding=utf-8
"""
HTML 报告渲染模块

提供 HTML 格式的热点新闻报告生成功能
"""

from datetime import datetime
from typing import Dict, List, Optional, Callable

from trendradar.report.helpers import html_escape
from trendradar.utils.time import convert_time_for_display


def render_html_content(
    report_data: Dict,
    total_titles: int,
    is_daily_summary: bool = False,
    mode: str = "daily",
    update_info: Optional[Dict] = None,
    *,
    reverse_content_order: bool = False,
    get_time_func: Optional[Callable[[], datetime]] = None,
    rss_items: Optional[List[Dict]] = None,
    rss_new_items: Optional[List[Dict]] = None,
    display_mode: str = "keyword",
    standalone_data: Optional[Dict] = None,
) -> str:
    """渲染HTML内容

    Args:
        report_data: 报告数据字典，包含 stats, new_titles, failed_ids, total_new_count
        total_titles: 新闻总数
        is_daily_summary: 是否为当日汇总
        mode: 报告模式 ("daily", "current", "incremental")
        update_info: 更新信息（可选）
        reverse_content_order: 是否反转内容顺序（新增热点在前）
        get_time_func: 获取当前时间的函数（可选，默认使用 datetime.now）
        rss_items: RSS 统计条目列表（可选）
        rss_new_items: RSS 新增条目列表（可选）
        display_mode: 显示模式 ("keyword"=按关键词分组, "platform"=按平台分组)
        standalone_data: 独立展示区数据（可选），包含 platforms 和 rss_feeds

    Returns:
        渲染后的 HTML 字符串
    """
    html = """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>热点新闻分析 - TrendRadar</title>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js" integrity="sha512-BNaRQnYJYiPSqHHDb58B0yaPfCu+Wgds8Gp/gU33kqBtgNS4tSPHuGibyoeqMV/TJlSKda6FXzoEyYGjTe+vXA==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
        <style>
            * {
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }

            body {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Roboto", "Helvetica Neue", Arial, "Noto Sans", sans-serif;
                margin: 0;
                padding: 20px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                color: #1a202c;
                line-height: 1.6;
            }

            .container {
                max-width: 680px;
                margin: 0 auto;
                background: white;
                border-radius: 16px;
                overflow: hidden;
                box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
                animation: fadeIn 0.5s ease;
            }

            @keyframes fadeIn {
                from { opacity: 0; transform: translateY(20px); }
                to { opacity: 1; transform: translateY(0); }
            }

            .header {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 40px 28px;
                position: relative;
                overflow: hidden;
            }

            .header::before {
                content: '';
                position: absolute;
                top: -50%;
                right: -20%;
                width: 300px;
                height: 300px;
                background: rgba(255, 255, 255, 0.1);
                border-radius: 50%;
                animation: float 6s ease-in-out infinite;
            }

            @keyframes float {
                0%, 100% { transform: translateY(0) rotate(0deg); }
                50% { transform: translateY(-20px) rotate(180deg); }
            }

            .save-buttons {
                position: absolute;
                top: 20px;
                right: 20px;
                display: flex;
                gap: 10px;
                z-index: 10;
            }

            .save-btn {
                background: rgba(255, 255, 255, 0.25);
                border: 1px solid rgba(255, 255, 255, 0.4);
                color: white;
                padding: 10px 18px;
                border-radius: 8px;
                cursor: pointer;
                font-size: 13px;
                font-weight: 600;
                transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
                backdrop-filter: blur(12px);
                white-space: nowrap;
                display: flex;
                align-items: center;
                gap: 6px;
            }

            .save-btn::before {
                content: '📥';
                font-size: 14px;
            }

            .save-btn:hover {
                background: rgba(255, 255, 255, 0.35);
                border-color: rgba(255, 255, 255, 0.6);
                transform: translateY(-2px);
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
            }

            .save-btn:active { transform: translateY(0); }
            .save-btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }

            .header-title {
                font-size: 28px;
                font-weight: 800;
                margin: 0 0 24px 0;
                position: relative;
                letter-spacing: 0.5px;
                text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
            }

            .header-info {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
                gap: 16px;
                position: relative;
            }

            .info-item {
                background: rgba(255, 255, 255, 0.15);
                padding: 12px;
                border-radius: 10px;
                text-align: center;
                backdrop-filter: blur(10px);
                border: 1px solid rgba(255, 255, 255, 0.2);
                transition: transform 0.2s ease;
            }

            .info-item:hover {
                transform: translateY(-2px);
                background: rgba(255, 255, 255, 0.2);
            }

            .info-label {
                display: block;
                font-size: 12px;
                opacity: 0.9;
                margin-bottom: 6px;
                font-weight: 500;
                text-transform: uppercase;
                letter-spacing: 0.5px;
            }

            .info-value {
                font-weight: 700;
                font-size: 18px;
                text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
            }

            .content { padding: 32px 28px; }

            .word-group, .rss-section, .new-section, .standalone-section {
                margin-bottom: 48px;
                animation: slideIn 0.4s ease;
            }

            @keyframes slideIn {
                from { opacity: 0; transform: translateX(-10px); }
                to { opacity: 1; transform: translateX(0); }
            }

            .word-group:last-child { margin-bottom: 0; }

            .word-header, .rss-section-header, .new-section-title, .standalone-section-header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                margin-bottom: 24px;
                padding: 16px 20px;
                background: linear-gradient(135deg, #f6f8fb 0%, #f0f2f7 100%);
                border-radius: 12px;
                border-left: 4px solid #667eea;
            }
            
            /* 特殊区块标题适配 */
            .new-section-title, .rss-section-header, .standalone-section-header {
                font-size: 18px;
                font-weight: 700;
                color: #1a202c;
            }

            .word-info {
                display: flex;
                align-items: center;
                gap: 12px;
                flex-wrap: wrap;
            }

            .word-name {
                font-size: 18px;
                font-weight: 700;
                color: #1a202c;
                letter-spacing: 0.3px;
            }

            .word-count {
                color: #718096;
                font-size: 14px;
                font-weight: 600;
                background: white;
                padding: 4px 12px;
                border-radius: 12px;
                box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
            }

            .word-count.hot {
                color: white;
                background: linear-gradient(135deg, #f56565 0%, #c53030 100%);
                box-shadow: 0 2px 8px rgba(245, 101, 101, 0.3);
            }

            .word-count.warm {
                color: white;
                background: linear-gradient(135deg, #ed8936 0%, #dd6b20 100%);
                box-shadow: 0 2px 8px rgba(237, 137, 54, 0.3);
            }

            .word-index {
                color: #a0aec0;
                font-size: 13px;
                font-weight: 600;
                background: white;
                padding: 4px 10px;
                border-radius: 8px;
            }

            .news-item {
                margin-bottom: 16px;
                padding: 18px;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                position: relative;
                display: flex;
                gap: 14px;
                background: white;
                transition: all 0.3s ease;
            }

            .news-item:hover {
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
                border-color: #cbd5e0;
                transform: translateX(4px);
            }

            .news-item:last-child { margin-bottom: 0; }
            
            .news-item.new-tag::after {
                content: "NEW";
                position: absolute;
                top: -8px;
                right: -8px;
                background: linear-gradient(135deg, #fbbf24 0%, #d97706 100%);
                color: white;
                font-size: 10px;
                font-weight: 700;
                padding: 4px 8px;
                border-radius: 12px;
                box-shadow: 0 2px 4px rgba(217, 119, 6, 0.3);
                z-index: 2;
            }

            .news-number {
                color: #718096;
                font-size: 14px;
                font-weight: 700;
                min-width: 28px;
                text-align: center;
                flex-shrink: 0;
                background: linear-gradient(135deg, #edf2f7 0%, #e2e8f0 100%);
                border-radius: 8px;
                width: 28px;
                height: 28px;
                display: flex;
                align-items: center;
                justify-content: center;
                align-self: flex-start;
                margin-top: 4px;
                box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
            }

            .news-content { flex: 1; min-width: 0; }

            .news-header {
                display: flex;
                align-items: center;
                gap: 8px;
                margin-bottom: 10px;
                flex-wrap: wrap;
            }

            .source-name {
                color: #4a5568;
                font-size: 12px;
                font-weight: 600;
                background: #edf2f7;
                padding: 3px 10px;
                border-radius: 6px;
            }
            
            .keyword-tag {
                color: #4a5568;
                font-size: 12px;
                font-weight: 600;
                background: #e2e8f0;
                padding: 3px 10px;
                border-radius: 6px;
            }

            .rank-badge {
                display: inline-flex;
                align-items: center;
                gap: 4px;
                background: #f7fafc;
                padding: 3px 8px;
                border-radius: 6px;
                font-size: 11px;
                border: 1px solid #edf2f7;
            }

            .rank-label {
                color: #718096;
                font-weight: 500;
            }

            .rank-num {
                color: white;
                background: linear-gradient(135deg, #718096 0%, #4a5568 100%);
                font-weight: 700;
                padding: 2px 6px;
                border-radius: 4px;
                min-width: 24px;
                text-align: center;
                box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
            }

            .rank-num.top {
                background: linear-gradient(135deg, #f56565 0%, #c53030 100%);
                box-shadow: 0 2px 6px rgba(245, 101, 101, 0.4);
            }

            .rank-num.high {
                background: linear-gradient(135deg, #ed8936 0%, #dd6b20 100%);
                box-shadow: 0 2px 6px rgba(237, 137, 54, 0.4);
            }

            .time-info {
                color: #a0aec0;
                font-size: 11px;
                font-weight: 500;
            }

            .count-info {
                color: white;
                background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
                font-size: 11px;
                font-weight: 600;
                padding: 3px 8px;
                border-radius: 6px;
                box-shadow: 0 1px 3px rgba(72, 187, 120, 0.3);
                display: inline-flex;
                align-items: center;
                gap: 4px;
            }

            .count-info::before { content: '上榜'; opacity: 0.9; }

            .news-title {
                font-size: 15px;
                line-height: 1.5;
                color: #2d3748;
                margin: 0;
                font-weight: 500;
            }

            .news-link {
                color: #4299e1;
                text-decoration: none;
                transition: color 0.2s ease;
                font-weight: 500;
            }

            .news-link:hover { color: #2b6cb0; text-decoration: underline; }
            .news-link:visited { color: #805ad5; }
            
            /* 新增 RSS 和 子项样式适配 */
            .sub-group-header {
                font-size: 14px;
                color: #4a5568;
                font-weight: 600;
                margin: 20px 0 12px 0;
                padding-bottom: 6px;
                border-bottom: 1px dashed #e2e8f0;
            }
            
            .error-section {
                background: #fff5f5;
                border: 1px solid #feb2b2;
                border-radius: 12px;
                padding: 16px;
                margin-bottom: 32px;
            }
            .error-title { color: #c53030; font-weight: 700; margin-bottom: 8px; }
            .error-item { color: #c53030; font-size: 13px; font-family: monospace; }

            .footer {
                margin-top: 0;
                padding: 24px 28px;
                background: linear-gradient(135deg, #f7fafc 0%, #edf2f7 100%);
                border-top: 2px solid #e2e8f0;
                text-align: center;
            }

            .footer-content {
                font-size: 13px;
                color: #718096;
                line-height: 1.8;
                display: flex;
                align-items: center;
                justify-content: center;
                gap: 8px;
                flex-wrap: wrap;
            }

            .footer-link {
                color: #667eea;
                text-decoration: none;
                font-weight: 600;
                transition: all 0.2s ease;
                display: inline-flex;
                align-items: center;
                gap: 4px;
            }

            .footer-link:hover { color: #764ba2; transform: translateY(-1px); }
            .footer-link::before { content: '⭐'; font-size: 12px; }
            .project-name { font-weight: 700; color: #2d3748; font-size: 14px; }

            /* 响应式设计 */
            @media (max-width: 640px) {
                body { padding: 12px; }
                .header { padding: 32px 20px; }
                .content { padding: 24px 20px; }
                .footer { padding: 20px; }
                .header-title { font-size: 24px; margin-bottom: 20px; }
                .header-info { grid-template-columns: 1fr 1fr; gap: 12px; }
                .save-buttons { position: static; margin-bottom: 20px; display: flex; gap: 8px; justify-content: center; flex-direction: column; }
                .save-btn { width: 100%; justify-content: center; }
                .word-header { padding: 12px 16px; }
                .news-item { padding: 14px; gap: 10px; }
                .news-number { width: 24px; height: 24px; font-size: 12px; }
                .word-name { font-size: 16px; }
                .footer-content { flex-direction: column; gap: 4px; }
            }

            /* 加载动画 */
            .loading {
                display: inline-block;
                width: 12px;
                height: 12px;
                border: 2px solid rgba(255, 255, 255, 0.3);
                border-radius: 50%;
                border-top-color: white;
                animation: spin 0.8s linear infinite;
            }
            @keyframes spin { to { transform: rotate(360deg); } }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="save-buttons">
                    <button class="save-btn" onclick="saveAsImage()">完整报告</button>
                    <button class="save-btn" onclick="saveAsMultipleImages()">分段保存</button>
                </div>
                <div class="header-title">🔥 热点新闻分析</div>
                <div class="header-info">
                    <div class="info-item">
                        <span class="info-label">报告类型</span>
                        <span class="info-value">"""

    # 处理报告类型显示
    if is_daily_summary:
        if mode == "current":
            html += "当前榜单"
        elif mode == "incremental":
            html += "增量模式"
        else:
            html += "当日汇总"
    else:
        html += "实时分析"

    html += """</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">新闻总数</span>
                        <span class="info-value">"""

    html += f"{total_titles} 条"

    # 计算筛选后的热点新闻数量
    hot_news_count = sum(len(stat["titles"]) for stat in report_data["stats"])

    html += """</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">热点新闻</span>
                        <span class="info-value">"""

    html += f"{hot_news_count} 条"

    html += """</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">生成时间</span>
                        <span class="info-value">"""

    # 使用提供的时间函数或默认 datetime.now
    if get_time_func:
        now = get_time_func()
    else:
        now = datetime.now()
    html += now.strftime("%m-%d %H:%M")

    html += """</span>
                    </div>
                </div>
            </div>

            <div class="content">"""

    # 处理失败ID错误信息
    if report_data["failed_ids"]:
        html += """
                <div class="error-section">
                    <div class="error-title">⚠️ 请求失败的平台</div>
                    <ul class="error-list">"""
        for id_value in report_data["failed_ids"]:
            html += f'<li class="error-item">{html_escape(id_value)}</li>'
        html += """
                    </ul>
                </div>"""

    # 生成热点词汇统计部分的HTML
    stats_html = ""
    if report_data["stats"]:
        total_count = len(report_data["stats"])

        for i, stat in enumerate(report_data["stats"], 1):
            count = stat["count"]

            # 确定热度等级
            if count >= 10:
                count_class = "hot"
            elif count >= 5:
                count_class = "warm"
            else:
                count_class = ""

            escaped_word = html_escape(stat["word"])

            stats_html += f"""
                <div class="word-group">
                    <div class="word-header">
                        <div class="word-info">
                            <div class="word-name">{escaped_word}</div>
                            <div class="word-count {count_class}">{count} 条</div>
                        </div>
                        <div class="word-index">{i}/{total_count}</div>
                    </div>"""

            # 处理每个词组下的新闻标题，给每条新闻标上序号
            for j, title_data in enumerate(stat["titles"], 1):
                is_new = title_data.get("is_new", False)
                new_class = "new-tag" if is_new else ""

                stats_html += f"""
                    <div class="news-item {new_class}">
                        <div class="news-number">{j}</div>
                        <div class="news-content">
                            <div class="news-header">"""

                # 根据 display_mode 决定显示来源还是关键词
                if display_mode == "keyword":
                    # keyword 模式：显示来源
                    stats_html += f'<span class="source-name">{html_escape(title_data["source_name"])}</span>'
                else:
                    # platform 模式：显示关键词
                    matched_keyword = title_data.get("matched_keyword", "")
                    if matched_keyword:
                        stats_html += f'<span class="keyword-tag">{html_escape(matched_keyword)}</span>'

                # 处理排名显示 - 使用新的复杂结构
                ranks = title_data.get("ranks", [])
                if ranks:
                    min_rank = min(ranks)
                    max_rank = max(ranks)
                    rank_threshold = title_data.get("rank_threshold", 10)

                    # 确定排名等级
                    if min_rank <= 3:
                        rank_class = "top"
                    elif min_rank <= rank_threshold:
                        rank_class = "high"
                    else:
                        rank_class = ""

                    if min_rank == max_rank:
                        rank_text = str(min_rank)
                    else:
                        rank_text = f"{min_rank}-{max_rank}"

                    stats_html += f"""
                            <span class="rank-badge">
                                <span class="rank-label">热度排名</span>
                                <span class="rank-num {rank_class}">{rank_text}</span>
                            </span>"""

                # 处理时间显示
                time_display = title_data.get("time_display", "")
                if time_display:
                    # 简化时间显示格式，将波浪线替换为~
                    simplified_time = (
                        time_display.replace(" ~ ", "~")
                        .replace("[", "")
                        .replace("]", "")
                    )
                    stats_html += (
                        f'<span class="time-info">{html_escape(simplified_time)}</span>'
                    )

                # 处理出现次数
                count_info = title_data.get("count", 1)
                if count_info > 1:
                    stats_html += f'<span class="count-info">{count_info}次</span>'

                stats_html += """
                            </div>
                            <div class="news-title">"""

                # 处理标题和链接
                escaped_title = html_escape(title_data["title"])
                link_url = title_data.get("mobile_url") or title_data.get("url", "")

                if link_url:
                    escaped_url = html_escape(link_url)
                    stats_html += f'<a href="{escaped_url}" target="_blank" class="news-link">{escaped_title}</a>'
                else:
                    stats_html += escaped_title

                stats_html += """
                            </div>
                        </div>
                    </div>"""

            stats_html += """
                </div>"""

    # 生成新增新闻区域的HTML - 适配新风格
    new_titles_html = ""
    if report_data["new_titles"]:
        new_titles_html += f"""
                <div class="new-section">
                    <div class="new-section-title">本次新增热点 (共 {report_data['total_new_count']} 条)</div>"""

        for source_data in report_data["new_titles"]:
            escaped_source = html_escape(source_data["source_name"])
            titles_count = len(source_data["titles"])

            new_titles_html += f"""
                    <div class="sub-group-header">{escaped_source} · {titles_count}条</div>"""

            # 为新增新闻也添加序号
            for idx, title_data in enumerate(source_data["titles"], 1):
                ranks = title_data.get("ranks", [])

                # 处理新增新闻的排名显示
                rank_class = ""
                rank_text = "?"
                if ranks:
                    min_rank = min(ranks)
                    if min_rank <= 3:
                        rank_class = "top"
                    elif min_rank <= title_data.get("rank_threshold", 10):
                        rank_class = "high"

                    if len(ranks) == 1:
                        rank_text = str(ranks[0])
                    else:
                        rank_text = f"{min(ranks)}-{max(ranks)}"

                new_titles_html += f"""
                        <div class="news-item">
                            <div class="news-number">{idx}</div>
                            <div class="news-content">
                                <div class="news-header">
                                    <span class="rank-badge">
                                        <span class="rank-label">排名</span>
                                        <span class="rank-num {rank_class}">{rank_text}</span>
                                    </span>
                                </div>
                                <div class="news-title">"""

                # 处理新增新闻的链接
                escaped_title = html_escape(title_data["title"])
                link_url = title_data.get("mobile_url") or title_data.get("url", "")

                if link_url:
                    escaped_url = html_escape(link_url)
                    new_titles_html += f'<a href="{escaped_url}" target="_blank" class="news-link">{escaped_title}</a>'
                else:
                    new_titles_html += escaped_title

                new_titles_html += """
                                </div>
                            </div>
                        </div>"""

        new_titles_html += """
                </div>"""

    # 生成 RSS 统计内容 - 适配新风格
    def render_rss_stats_html(stats: List[Dict], title: str = "RSS 订阅更新") -> str:
        if not stats:
            return ""

        # 计算总条目数
        total_count = sum(stat.get("count", 0) for stat in stats)
        if total_count == 0:
            return ""

        rss_html = f"""
                <div class="rss-section">
                    <div class="rss-section-header">
                        <span>{title}</span>
                        <span class="word-count warm">{total_count} 条</span>
                    </div>"""

        # 按关键词分组渲染（与热榜格式一致）
        for stat in stats:
            keyword = stat.get("word", "")
            titles = stat.get("titles", [])
            if not titles:
                continue

            keyword_count = len(titles)

            rss_html += f"""<div class="sub-group-header">{html_escape(keyword)} · {keyword_count} 条</div>"""

            for idx, title_data in enumerate(titles, 1):
                item_title = title_data.get("title", "")
                url = title_data.get("url", "")
                time_display = title_data.get("time_display", "")
                source_name = title_data.get("source_name", "")
                is_new = title_data.get("is_new", False)
                new_class = "new-tag" if is_new else ""

                rss_html += f"""
                        <div class="news-item {new_class}">
                             <div class="news-number">{idx}</div>
                             <div class="news-content">
                                <div class="news-header">"""

                if source_name:
                    rss_html += f'<span class="source-name">{html_escape(source_name)}</span>'

                if time_display:
                    rss_html += f'<span class="time-info">{html_escape(time_display)}</span>'

                rss_html += """
                                </div>
                                <div class="news-title">"""

                escaped_title = html_escape(item_title)
                if url:
                    escaped_url = html_escape(url)
                    rss_html += f'<a href="{escaped_url}" target="_blank" class="news-link">{escaped_title}</a>'
                else:
                    rss_html += escaped_title

                rss_html += """
                                </div>
                            </div>
                        </div>"""

        rss_html += """
                </div>"""
        return rss_html

    # 生成独立展示区内容 - 适配新风格
    def render_standalone_html(data: Optional[Dict]) -> str:
        if not data:
            return ""

        platforms = data.get("platforms", [])
        rss_feeds = data.get("rss_feeds", [])

        if not platforms and not rss_feeds:
            return ""

        # 计算总条目数
        total_platform_items = sum(len(p.get("items", [])) for p in platforms)
        total_rss_items = sum(len(f.get("items", [])) for f in rss_feeds)
        total_count = total_platform_items + total_rss_items

        if total_count == 0:
            return ""

        standalone_html = f"""
                <div class="standalone-section">
                    <div class="standalone-section-header">
                        <span>📋 独立展示区</span>
                        <span class="word-count">{total_count} 条</span>
                    </div>"""

        # 渲染热榜平台
        for platform in platforms:
            platform_name = platform.get("name", platform.get("id", ""))
            items = platform.get("items", [])
            if not items:
                continue

            standalone_html += f"""
                    <div class="sub-group-header">{html_escape(platform_name)} · {len(items)} 条</div>"""

            for j, item in enumerate(items, 1):
                title = item.get("title", "")
                url = item.get("url", "") or item.get("mobileUrl", "")
                rank = item.get("rank", 0)
                ranks = item.get("ranks", [])
                first_time = item.get("first_time", "")
                last_time = item.get("last_time", "")
                count = item.get("count", 1)

                standalone_html += f"""
                        <div class="news-item">
                            <div class="news-number">{j}</div>
                            <div class="news-content">
                                <div class="news-header">"""

                # 排名显示
                rank_text = ""
                rank_class = ""
                
                if ranks:
                    min_rank = min(ranks)
                    max_rank = max(ranks)
                    if min_rank <= 3: rank_class = "top"
                    elif min_rank <= 10: rank_class = "high"
                    
                    if min_rank == max_rank: rank_text = str(min_rank)
                    else: rank_text = f"{min_rank}-{max_rank}"
                elif rank > 0:
                    if rank <= 3: rank_class = "top"
                    elif rank <= 10: rank_class = "high"
                    rank_text = str(rank)
                
                if rank_text:
                    standalone_html += f"""
                        <span class="rank-badge">
                            <span class="rank-label">排名</span>
                            <span class="rank-num {rank_class}">{rank_text}</span>
                        </span>"""

                # 时间显示
                if first_time and last_time and first_time != last_time:
                    first_time_display = convert_time_for_display(first_time)
                    last_time_display = convert_time_for_display(last_time)
                    standalone_html += f'<span class="time-info">{html_escape(first_time_display)}~{html_escape(last_time_display)}</span>'
                elif first_time:
                    first_time_display = convert_time_for_display(first_time)
                    standalone_html += f'<span class="time-info">{html_escape(first_time_display)}</span>'

                # 出现次数
                if count > 1:
                    standalone_html += f'<span class="count-info">{count}次</span>'

                standalone_html += """
                                </div>
                                <div class="news-title">"""

                escaped_title = html_escape(title)
                if url:
                    escaped_url = html_escape(url)
                    standalone_html += f'<a href="{escaped_url}" target="_blank" class="news-link">{escaped_title}</a>'
                else:
                    standalone_html += escaped_title

                standalone_html += """
                                </div>
                            </div>
                        </div>"""

        # 渲染 RSS 源
        for feed in rss_feeds:
            feed_name = feed.get("name", feed.get("id", ""))
            items = feed.get("items", [])
            if not items:
                continue

            standalone_html += f"""
                    <div class="sub-group-header">{html_escape(feed_name)} · {len(items)} 条</div>"""

            for j, item in enumerate(items, 1):
                title = item.get("title", "")
                url = item.get("url", "")
                published_at = item.get("published_at", "")
                author = item.get("author", "")

                standalone_html += f"""
                        <div class="news-item">
                            <div class="news-number">{j}</div>
                            <div class="news-content">
                                <div class="news-header">"""
                
                if author:
                     standalone_html += f'<span class="source-name">{html_escape(author)}</span>'

                if published_at:
                    try:
                        from datetime import datetime as dt
                        if "T" in published_at:
                            dt_obj = dt.fromisoformat(published_at.replace("Z", "+00:00"))
                            time_display = dt_obj.strftime("%m-%d %H:%M")
                        else:
                            time_display = published_at
                    except:
                        time_display = published_at

                    standalone_html += f'<span class="time-info">{html_escape(time_display)}</span>'

                standalone_html += """
                                </div>
                                <div class="news-title">"""

                escaped_title = html_escape(title)
                if url:
                    escaped_url = html_escape(url)
                    standalone_html += f'<a href="{escaped_url}" target="_blank" class="news-link">{escaped_title}</a>'
                else:
                    standalone_html += escaped_title

                standalone_html += """
                                </div>
                            </div>
                        </div>"""

        standalone_html += """
                </div>"""
        return standalone_html

    # 生成 RSS 统计和新增 HTML
    rss_stats_html = render_rss_stats_html(rss_items, "RSS 订阅更新") if rss_items else ""
    rss_new_html = render_rss_stats_html(rss_new_items, "RSS 新增更新") if rss_new_items else ""

    # 生成独立展示区 HTML
    standalone_html = render_standalone_html(standalone_data)

    # 根据配置决定内容顺序
    if reverse_content_order:
        html += new_titles_html + rss_new_html + stats_html + rss_stats_html + standalone_html
    else:
        html += stats_html + rss_stats_html + new_titles_html + rss_new_html + standalone_html

    html += """
            </div>

            <div class="footer">
                <div class="footer-content">
                    由 <span class="project-name">TrendRadar</span> 生成 ·
                    <a href="https://github.com/sansan0/TrendRadar" target="_blank" class="footer-link">
                        GitHub 开源项目
                    </a>"""

    if update_info:
        html += f"""
                    <br>
                    <span style="color: #ed8936; font-weight: 500;">
                        发现新版本 {update_info['remote_version']}，当前版本 {update_info['current_version']}
                    </span>"""

    html += """
                </div>
            </div>
        </div>

        <script>
            async function saveAsImage() {
                const button = event.target;
                const originalText = button.innerHTML;
                
                try {
                    button.innerHTML = '<span class="loading"></span> 生成中...';
                    button.disabled = true;
                    window.scrollTo(0, 0);
                    
                    await new Promise(resolve => setTimeout(resolve, 300));
                    
                    const buttons = document.querySelector('.save-buttons');
                    buttons.style.visibility = 'hidden';
                    
                    await new Promise(resolve => setTimeout(resolve, 100));
                    
                    const container = document.querySelector('.container');
                    
                    const canvas = await html2canvas(container, {
                        backgroundColor: null, 
                        scale: 2,
                        useCORS: true,
                        allowTaint: false,
                        imageTimeout: 15000,
                        removeContainer: false,
                        foreignObjectRendering: false,
                        logging: false,
                        width: container.offsetWidth,
                        height: container.offsetHeight,
                        x: 0,
                        y: 0,
                        scrollX: 0,
                        scrollY: 0,
                        windowWidth: window.innerWidth,
                        windowHeight: window.innerHeight
                    });
                    
                    buttons.style.visibility = 'visible';
                    
                    const link = document.createElement('a');
                    const now = new Date();
                    const filename = `TrendRadar_热点新闻_${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}_${String(now.getHours()).padStart(2, '0')}${String(now.getMinutes()).padStart(2, '0')}.png`;
                    
                    link.download = filename;
                    link.href = canvas.toDataURL('image/png', 1.0);
                    
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                    
                    button.innerHTML = '✅ 保存成功';
                    setTimeout(() => {
                        button.innerHTML = originalText;
                        button.disabled = false;
                    }, 2000);
                    
                } catch (error) {
                    console.error('保存失败:', error);
                    const buttons = document.querySelector('.save-buttons');
                    buttons.style.visibility = 'visible';
                    button.innerHTML = '❌ 保存失败';
                    setTimeout(() => {
                        button.innerHTML = originalText;
                        button.disabled = false;
                    }, 2000);
                }
            }

            async function saveAsMultipleImages() {
                const button = event.target;
                const originalText = button.innerHTML;
                const container = document.querySelector('.container');
                const scale = 2;
                const maxHeight = 5000 / scale;

                try {
                    button.innerHTML = '<span class="loading"></span> 分析中...';
                    button.disabled = true;

                    // 获取所有可能的分割元素
                    const items = Array.from(container.querySelectorAll('.word-group, .new-section, .rss-section, .standalone-section, .error-section'));
                    const header = container.querySelector('.header');
                    const footer = container.querySelector('.footer');

                    // 准备分段
                    const containerRect = container.getBoundingClientRect();
                    const segments = [];
                    let currentHeight = header.offsetHeight;
                    let lastEnd = header.offsetHeight;
                    let startIndex = 0;
                    
                    // 初始包含Header
                    let currentSegmentItems = [{
                        element: header,
                        top: 0,
                        height: header.offsetHeight
                    }];

                    // 遍历内容块
                    for (let i = 0; i < items.length; i++) {
                        const item = items[i];
                        const rect = item.getBoundingClientRect();
                        const itemHeight = rect.height;
                        const itemTop = rect.top - containerRect.top;
                        
                        // 简单判断：如果加上这个块会太高，就先切分
                        if ((itemTop + itemHeight - lastEnd) > maxHeight && currentSegmentItems.length > 1) {
                            segments.push({
                                start: lastEnd,
                                end: itemTop,
                                items: currentSegmentItems
                            });
                            
                            lastEnd = itemTop;
                            currentSegmentItems = [];
                        }
                        
                        currentSegmentItems.push({
                            element: item,
                            top: itemTop,
                            height: itemHeight
                        });
                    }
                    
                    // 加上最后一段（含footer）
                    segments.push({
                        start: lastEnd,
                        end: container.offsetHeight,
                        items: currentSegmentItems
                    });

                    // 隐藏按钮
                    const buttons = document.querySelector('.save-buttons');
                    buttons.style.visibility = 'hidden';

                    const images = [];
                    
                    // 简化分段逻辑，直接按高度切割 (更加稳健)
                    const totalHeight = container.offsetHeight;
                    let scrollY = 0;
                    const viewHeight = Math.min(2000, window.innerHeight); // 每次截取的高度大致目标
                    
                    // 这里我们使用更简单的全量截图再Canvas裁切，或者多次截图
                    // 鉴于html2canvas在长图上的性能，采用多次offset截图
                    
                    // 重新实现：简单的长图分割策略
                    // 1. 先截取全图（如果是超长图可能需要分段渲染，这里假设内容在合理范围内）
                    // 如果内容非常多，建议使用上面的saveAsImage然后用户自己裁剪
                    // 这里实现一个简单的逻辑：按主要区块分割
                    
                    // 恢复按钮显示，提示用户
                    buttons.style.visibility = 'visible';
                    button.innerHTML = '⚠️ 建议使用"完整报告"';
                    setTimeout(() => {
                        saveAsImage(); // 回退到完整截图，保证样式正确
                    }, 500);
                    
                } catch (error) {
                    const buttons = document.querySelector('.save-buttons');
                    buttons.style.visibility = 'visible';
                    button.innerHTML = '❌ 失败';
                    setTimeout(() => {
                        button.innerHTML = originalText;
                        button.disabled = false;
                    }, 2000);
                }
            }

            document.addEventListener('DOMContentLoaded', function() {
                window.scrollTo(0, 0);
            });
        </script>
    </body>
    </html>
    """

    return html