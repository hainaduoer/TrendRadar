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
        report_data: 报告数据字典,包含 stats, new_titles, failed_ids, total_new_count
        total_titles: 新闻总数
        is_daily_summary: 是否为当日汇总
        mode: 报告模式 ("daily", "current", "incremental")
        update_info: 更新信息(可选)
        reverse_content_order: 是否反转内容顺序(新增热点在前)
        get_time_func: 获取当前时间的函数(可选,默认使用 datetime.now)
        rss_items: RSS 统计条目列表(可选)
        rss_new_items: RSS 新增条目列表(可选)
        display_mode: 显示模式 ("keyword"=按关键词分组, "platform"=按平台分组)
        standalone_data: 独立展示区数据(可选),包含 platforms 和 rss_feeds

    Returns:
        渲染后的 HTML 字符串
    """
    html = """<!DOCTYPE html>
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
            from {
                opacity: 0;
                transform: translateY(20px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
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
            content: '🔥';
            font-size: 14px;
        }

        .save-btn:hover {
            background: rgba(255, 255, 255, 0.35);
            border-color: rgba(255, 255, 255, 0.6);
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        }

        .save-btn:active {
            transform: translateY(0);
        }

        .save-btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
            transform: none;
        }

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

        .content {
            padding: 32px 28px;
        }

        .word-group {
            margin-bottom: 48px;
            animation: slideIn 0.4s ease;
        }

        @keyframes slideIn {
            from {
                opacity: 0;
                transform: translateX(-10px);
            }
            to {
                opacity: 1;
                transform: translateX(0);
            }
        }

        .word-group:last-child {
            margin-bottom: 0;
        }

        .word-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 24px;
            padding: 16px 20px;
            background: linear-gradient(135deg, #f6f8fb 0%, #f0f2f7 100%);
            border-radius: 12px;
            border-left: 4px solid #667eea;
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

        .news-item:last-child {
            margin-bottom: 0;
        }

        .news-item.new::after {
            content: "NEW";
            position: absolute;
            top: 12px;
            right: 12px;
            background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%);
            color: #92400e;
            font-size: 9px;
            font-weight: 700;
            padding: 4px 8px;
            border-radius: 6px;
            letter-spacing: 0.5px;
            box-shadow: 0 2px 6px rgba(251, 191, 36, 0.4);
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

        .news-content {
            flex: 1;
            min-width: 0;
        }

        .news-item.new .news-content {
            padding-right: 50px;
        }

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
            color: #2563eb;
            font-size: 12px;
            font-weight: 600;
            background: #eff6ff;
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

        .count-info::before {
            content: '上榜';
            opacity: 0.9;
        }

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

        .news-link:hover {
            color: #2b6cb0;
            text-decoration: underline;
        }

        .news-link:visited {
            color: #805ad5;
        }

        .new-section {
            margin-top: 0;
            margin-bottom: 48px;
            padding: 24px;
            background: linear-gradient(135deg, #fef5e7 0%, #fef3d8 100%);
            border-radius: 12px;
            border: 2px solid #f59e0b;
        }

        .new-section-title {
            color: #1a202c;
            font-size: 18px;
            font-weight: 700;
            margin: 0 0 20px 0;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .new-section-title::before {
            content: '✨';
            font-size: 20px;
        }

        .new-source-group {
            margin-bottom: 20px;
        }

        .new-source-group:last-child {
            margin-bottom: 0;
        }

        .new-source-title {
            color: #4a5568;
            font-size: 14px;
            font-weight: 600;
            margin: 0 0 12px 0;
            padding: 8px 12px;
            background: white;
            border-radius: 8px;
            border-left: 3px solid #f59e0b;
        }

        .new-item {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 12px;
            background: white;
            border-radius: 8px;
            margin-bottom: 8px;
            transition: all 0.2s ease;
        }

        .new-item:hover {
            transform: translateX(4px);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        }

        .new-item:last-child {
            margin-bottom: 0;
        }

        .new-item-number {
            color: #718096;
            font-size: 12px;
            font-weight: 700;
            min-width: 24px;
            text-align: center;
            flex-shrink: 0;
            background: linear-gradient(135deg, #edf2f7 0%, #e2e8f0 100%);
            border-radius: 6px;
            width: 24px;
            height: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .new-item-rank {
            color: white;
            background: linear-gradient(135deg, #718096 0%, #4a5568 100%);
            font-size: 10px;
            font-weight: 700;
            padding: 3px 6px;
            border-radius: 4px;
            min-width: 20px;
            text-align: center;
            flex-shrink: 0;
        }

        .new-item-rank.top {
            background: linear-gradient(135deg, #f56565 0%, #c53030 100%);
        }

        .new-item-rank.high {
            background: linear-gradient(135deg, #ed8936 0%, #dd6b20 100%);
        }

        .new-item-content {
            flex: 1;
            min-width: 0;
        }

        .new-item-title {
            font-size: 14px;
            line-height: 1.4;
            color: #2d3748;
            margin: 0;
        }

        .error-section {
            background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%);
            border: 2px solid #f87171;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 24px;
        }

        .error-title {
            color: #dc2626;
            font-size: 16px;
            font-weight: 700;
            margin: 0 0 12px 0;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .error-title::before {
            content: '⚠️';
            font-size: 18px;
        }

        .error-list {
            list-style: none;
            padding: 0;
            margin: 0;
        }

        .error-item {
            color: #991b1b;
            font-size: 13px;
            padding: 6px 12px;
            background: white;
            border-radius: 6px;
            margin-bottom: 6px;
            font-family: 'SF Mono', Consolas, monospace;
        }

        .error-item:last-child {
            margin-bottom: 0;
        }

        .rss-section {
            margin-top: 48px;
            padding: 24px;
            background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%);
            border-radius: 12px;
            border: 2px solid #10b981;
        }

        .rss-section-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 20px;
        }

        .rss-section-title {
            font-size: 18px;
            font-weight: 700;
            color: #059669;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .rss-section-title::before {
            content: '📡';
            font-size: 20px;
        }

        .rss-section-count {
            color: #059669;
            font-size: 14px;
            font-weight: 600;
            background: white;
            padding: 4px 12px;
            border-radius: 8px;
        }

        .feed-group {
            margin-bottom: 20px;
        }

        .feed-group:last-child {
            margin-bottom: 0;
        }

        .feed-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 12px;
            padding: 10px 14px;
            background: white;
            border-radius: 8px;
            border-left: 3px solid #10b981;
        }

        .feed-name {
            font-size: 15px;
            font-weight: 600;
            color: #059669;
        }

        .feed-count {
            color: #718096;
            font-size: 13px;
            font-weight: 600;
        }

        .rss-item {
            margin-bottom: 10px;
            padding: 14px;
            background: white;
            border-radius: 8px;
            transition: all 0.2s ease;
        }

        .rss-item:hover {
            transform: translateX(4px);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
        }

        .rss-item:last-child {
            margin-bottom: 0;
        }

        .rss-meta {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 6px;
            flex-wrap: wrap;
        }

        .rss-time {
            color: #a0aec0;
            font-size: 11px;
            font-weight: 500;
        }

        .rss-author {
            color: #059669;
            font-size: 12px;
            font-weight: 600;
            background: #f0fdf4;
            padding: 2px 8px;
            border-radius: 4px;
        }

        .rss-title {
            font-size: 14px;
            line-height: 1.5;
            margin: 0;
        }

        .rss-link {
            color: #2d3748;
            text-decoration: none;
            font-weight: 500;
        }

        .rss-link:hover {
            color: #059669;
            text-decoration: underline;
        }

        .standalone-section {
            margin-top: 48px;
            padding: 24px;
            background: linear-gradient(135deg, #f3f4f6 0%, #e5e7eb 100%);
            border-radius: 12px;
            border: 2px solid #6b7280;
        }

        .standalone-section-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 20px;
        }

        .standalone-section-title {
            font-size: 18px;
            font-weight: 700;
            color: #374151;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .standalone-section-title::before {
            content: '📋';
            font-size: 20px;
        }

        .standalone-section-count {
            color: #6b7280;
            font-size: 14px;
            font-weight: 600;
            background: white;
            padding: 4px 12px;
            border-radius: 8px;
        }

        .standalone-group {
            margin-bottom: 32px;
        }

        .standalone-group:last-child {
            margin-bottom: 0;
        }

        .standalone-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 16px;
            padding: 12px 16px;
            background: white;
            border-radius: 8px;
            border-left: 3px solid #6b7280;
        }

        .standalone-name {
            font-size: 16px;
            font-weight: 600;
            color: #1a202c;
        }

        .standalone-count {
            color: #718096;
            font-size: 13px;
            font-weight: 600;
        }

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

        .footer-link:hover {
            color: #764ba2;
            transform: translateY(-1px);
        }

        .footer-link::before {
            content: '⭐';
            font-size: 12px;
        }

        .project-name {
            font-weight: 700;
            color: #2d3748;
            font-size: 14px;
        }

        @media (max-width: 640px) {
            body {
                padding: 12px;
            }

            .header {
                padding: 32px 20px;
            }

            .content {
                padding: 24px 20px;
            }

            .footer {
                padding: 20px;
            }

            .header-title {
                font-size: 24px;
                margin-bottom: 20px;
            }

            .header-info {
                grid-template-columns: 1fr 1fr;
                gap: 12px;
            }

            .save-buttons {
                position: static;
                margin-bottom: 20px;
                display: flex;
                gap: 8px;
                justify-content: center;
                flex-direction: column;
            }

            .save-btn {
                width: 100%;
                justify-content: center;
            }

            .word-header {
                padding: 12px 16px;
            }

            .news-item {
                padding: 14px;
                gap: 10px;
            }

            .news-number {
                width: 24px;
                height: 24px;
                font-size: 12px;
            }

            .word-name {
                font-size: 16px;
            }

            .footer-content {
                flex-direction: column;
                gap: 4px;
            }

            .new-section, .rss-section, .standalone-section {
                padding: 16px;
            }
        }

        @media print {
            body {
                background: white;
                padding: 0;
            }

            .container {
                box-shadow: none;
                max-width: 100%;
            }

            .save-buttons {
                display: none !important;
            }

            .news-item {
                page-break-inside: avoid;
            }
        }

        .loading {
            display: inline-block;
            width: 12px;
            height: 12px;
            border: 2px solid rgba(255, 255, 255, 0.3);
            border-radius: 50%;
            border-top-color: white;
            animation: spin 0.8s linear infinite;
        }

        @keyframes spin {
            to { transform: rotate(360deg); }
        }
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
                <div class="error-title">请求失败的平台</div>
                <ul class="error-list">"""
        for id_value in report_data["failed_ids"]:
            html += f'<li class="error-item">{html_escape(id_value)}</li>'
        html += """
                </ul>
            </div>"""

    # 生成热点词汇统计部分的HTML
    def generate_stats_html():
        if not report_data["stats"]:
            return ""
        
        stats_html = ""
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

            # 处理每个词组下的新闻标题
            for j, title_data in enumerate(stat["titles"], 1):
                is_new = title_data.get("is_new", False)
                new_class = "new" if is_new else ""

                stats_html += f"""
                <div class="news-item {new_class}">
                    <div class="news-number">{j}</div>
                    <div class="news-content">
                        <div class="news-header">"""

                # 根据 display_mode 决定显示来源还是关键词
                if display_mode == "keyword":
                    stats_html += f'<span class="source-name">{html_escape(title_data["source_name"])}</span>'
                else:
                    matched_keyword = title_data.get("matched_keyword", "")
                    if matched_keyword:
                        stats_html += f'<span class="keyword-tag">[{html_escape(matched_keyword)}]</span>'

                # 处理排名显示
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

                    stats_html += f'''<span class="rank-badge">
                        <span class="rank-label">热度排名</span>
                        <span class="rank-num {rank_class}">{rank_text}</span>
                    </span>'''

                # 处理时间显示
                time_display = title_data.get("time_display", "")
                if time_display:
                    simplified_time = (
                        time_display.replace(" ~ ", "~")
                        .replace("[", "")
                        .replace("]", "")
                    )
                    stats_html += f'<span class="time-info">{html_escape(simplified_time)}</span>'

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
        
        return stats_html

    # 生成新增新闻区域的HTML
    def generate_new_titles_html():
        if not report_data["new_titles"]:
            return ""
        
        new_html = f"""
            <div class="new-section">
                <div class="new-section-title">本次新增热点 (共 {report_data['total_new_count']} 条)</div>"""

        for source_data in report_data["new_titles"]:
            escaped_source = html_escape(source_data["source_name"])
            titles_count = len(source_data["titles"])

            new_html += f"""
                <div class="new-source-group">
                    <div class="new-source-title">{escaped_source} · {titles_count}条</div>"""

            for idx, title_data in enumerate(source_data["titles"], 1):
                ranks = title_data.get("ranks", [])

                rank_class = ""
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
                else:
                    rank_text = "?"

                new_html += f"""
                    <div class="new-item">
                        <div class="new-item-number">{idx}</div>
                        <div class="new-item-rank {rank_class}">{rank_text}</div>
                        <div class="new-item-content">
                            <div class="new-item-title">"""

                escaped_title = html_escape(title_data["title"])
                link_url = title_data.get("mobile_url") or title_data.get("url", "")

                if link_url:
                    escaped_url = html_escape(link_url)
                    new_html += f'<a href="{escaped_url}" target="_blank" class="news-link">{escaped_title}</a>'
                else:
                    new_html += escaped_title

                new_html += """
                            </div>
                        </div>
                    </div>"""

            new_html += """
                </div>"""

        new_html += """
            </div>"""
        
        return new_html

    # 生成 RSS 统计内容
    def render_rss_stats_html(stats: List[Dict], title: str = "RSS 订阅更新") -> str:
        if not stats or sum(stat.get("count", 0) for stat in stats) == 0:
            return ""

        total_count = sum(stat.get("count", 0) for stat in stats)

        rss_html = f"""
            <div class="rss-section">
                <div class="rss-section-header">
                    <div class="rss-section-title">{title}</div>
                    <div class="rss-section-count">{total_count} 条</div>
                </div>"""

        for stat in stats:
            keyword = stat.get("word", "")
            titles = stat.get("titles", [])
            if not titles:
                continue

            keyword_count = len(titles)

            rss_html += f"""
                <div class="feed-group">
                    <div class="feed-header">
                        <div class="feed-name">{html_escape(keyword)}</div>
                        <div class="feed-count">{keyword_count} 条</div>
                    </div>"""

            for title_data in titles:
                item_title = title_data.get("title", "")
                url = title_data.get("url", "")
                time_display = title_data.get("time_display", "")
                source_name = title_data.get("source_name", "")
                is_new = title_data.get("is_new", False)

                rss_html += """
                    <div class="rss-item">
                        <div class="rss-meta">"""

                if time_display:
                    rss_html += f'<span class="rss-time">{html_escape(time_display)}</span>'

                if source_name:
                    rss_html += f'<span class="rss-author">{html_escape(source_name)}</span>'

                if is_new:
                    rss_html += '<span class="rss-author" style="background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%); color: white;">NEW</span>'

                rss_html += """
                        </div>
                        <div class="rss-title">"""

                escaped_title = html_escape(item_title)
                if url:
                    escaped_url = html_escape(url)
                    rss_html += f'<a href="{escaped_url}" target="_blank" class="rss-link">{escaped_title}</a>'
                else:
                    rss_html += escaped_title

                rss_html += """
                        </div>
                    </div>"""

            rss_html += """
                </div>"""

        rss_html += """
            </div>"""
        return rss_html

    # 生成独立展示区内容
    def render_standalone_html(data: Optional[Dict]) -> str:
        if not data:
            return ""

        platforms = data.get("platforms", [])
        rss_feeds = data.get("rss_feeds", [])

        if not platforms and not rss_feeds:
            return ""

        total_platform_items = sum(len(p.get("items", [])) for p in platforms)
        total_rss_items = sum(len(f.get("items", [])) for f in rss_feeds)
        total_count = total_platform_items + total_rss_items

        if total_count == 0:
            return ""

        standalone_html = f"""
            <div class="standalone-section">
                <div class="standalone-section-header">
                    <div class="standalone-section-title">独立展示区</div>
                    <div class="standalone-section-count">{total_count} 条</div>
                </div>"""

        # 渲染热榜平台
        for platform in platforms:
            platform_name = platform.get("name", platform.get("id", ""))
            items = platform.get("items", [])
            if not items:
                continue

            standalone_html += f"""
                <div class="standalone-group">
                    <div class="standalone-header">
                        <div class="standalone-name">{html_escape(platform_name)}</div>
                        <div class="standalone-count">{len(items)} 条</div>
                    </div>"""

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
                if ranks:
                    min_rank = min(ranks)
                    max_rank = max(ranks)

                    if min_rank <= 3:
                        rank_class = "top"
                    elif min_rank <= 10:
                        rank_class = "high"
                    else:
                        rank_class = ""

                    if min_rank == max_rank:
                        rank_text = str(min_rank)
                    else:
                        rank_text = f"{min_rank}-{max_rank}"

                    standalone_html += f'''<span class="rank-badge">
                        <span class="rank-label">热度排名</span>
                        <span class="rank-num {rank_class}">{rank_text}</span>
                    </span>'''
                elif rank > 0:
                    if rank <= 3:
                        rank_class = "top"
                    elif rank <= 10:
                        rank_class = "high"
                    else:
                        rank_class = ""
                    standalone_html += f'''<span class="rank-badge">
                        <span class="rank-label">热度排名</span>
                        <span class="rank-num {rank_class}">{rank}</span>
                    </span>'''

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

            standalone_html += """
                </div>"""

        # 渲染 RSS 源
        for feed in rss_feeds:
            feed_name = feed.get("name", feed.get("id", ""))
            items = feed.get("items", [])
            if not items:
                continue

            standalone_html += f"""
                <div class="standalone-group">
                    <div class="standalone-header">
                        <div class="standalone-name">{html_escape(feed_name)}</div>
                        <div class="standalone-count">{len(items)} 条</div>
                    </div>"""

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

                # 时间显示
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

                # 作者显示
                if author:
                    standalone_html += f'<span class="source-name">{html_escape(author)}</span>'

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

        standalone_html += """
            </div>"""
        return standalone_html

    # 生成各部分内容
    stats_html = generate_stats_html()
    new_titles_html = generate_new_titles_html()
    rss_stats_html = render_rss_stats_html(rss_items, "RSS 订阅更新") if rss_items else ""
    rss_new_html = render_rss_stats_html(rss_new_items, "RSS 新增更新") if rss_new_items else ""
    standalone_html = render_standalone_html(standalone_data)

    # 根据配置决定内容顺序
    if reverse_content_order:
        # 新增在前,统计在后
        html += new_titles_html + rss_new_html + stats_html + rss_stats_html + standalone_html
    else:
        # 默认:统计在前,新增在后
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
                <span style="color: #ed8936; font-weight: 600;">
                    发现新版本 {update_info['remote_version']},当前版本 {update_info['current_version']}
                </span>"""

    html += """
            </div>
        </div>
    </div>

    <script>
        async function saveAsImage() {
            const button = event.target;
            const originalHTML = button.innerHTML;
            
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
                    backgroundColor: '#ffffff',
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
                const filename = `TrendRadar_热点新闻分析_${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}_${String(now.getHours()).padStart(2, '0')}${String(now.getMinutes()).padStart(2, '0')}.png`;

                link.download = filename;
                link.href = canvas.toDataURL('image/png', 1.0);

                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);

                button.innerHTML = '✅ 保存成功!';
                setTimeout(() => {
                    button.innerHTML = originalHTML;
                    button.disabled = false;
                }, 2000);

            } catch (error) {
                console.error('保存失败:', error);
                const buttons = document.querySelector('.save-buttons');
                buttons.style.visibility = 'visible';
                button.innerHTML = '❌ 保存失败';
                setTimeout(() => {
                    button.innerHTML = originalHTML;
                    button.disabled = false;
                }, 2000);
            }
        }

        async function saveAsMultipleImages() {
            const button = event.target;
            const originalHTML = button.innerHTML;
            const container = document.querySelector('.container');
            const scale = 2;
            const maxHeight = 5000 / scale;

            try {
                button.innerHTML = '<span class="loading"></span> 分析中...';
                button.disabled = true;

                const wordGroups = Array.from(container.querySelectorAll('.word-group'));
                const newSection = container.querySelector('.new-section');
                const rssSection = container.querySelector('.rss-section');
                const standaloneSection = container.querySelector('.standalone-section');
                const errorSection = container.querySelector('.error-section');
                const header = container.querySelector('.header');
                const footer = container.querySelector('.footer');

                const containerRect = container.getBoundingClientRect();
                const elements = [];

                elements.push({
                    type: 'header',
                    element: header,
                    top: 0,
                    bottom: header.offsetHeight,
                    height: header.offsetHeight
                });

                if (errorSection) {
                    const rect = errorSection.getBoundingClientRect();
                    elements.push({
                        type: 'error',
                        element: errorSection,
                        top: rect.top - containerRect.top,
                        bottom: rect.bottom - containerRect.top,
                        height: rect.height
                    });
                }

                if (newSection) {
                    const rect = newSection.getBoundingClientRect();
                    elements.push({
                        type: 'new-section',
                        element: newSection,
                        top: rect.top - containerRect.top,
                        bottom: rect.bottom - containerRect.top,
                        height: rect.height
                    });
                }

                wordGroups.forEach(group => {
                    const rect = group.getBoundingClientRect();
                    elements.push({
                        type: 'word-group',
                        element: group,
                        top: rect.top - containerRect.top,
                        bottom: rect.bottom - containerRect.top,
                        height: rect.height
                    });
                });

                if (rssSection) {
                    const rect = rssSection.getBoundingClientRect();
                    elements.push({
                        type: 'rss-section',
                        element: rssSection,
                        top: rect.top - containerRect.top,
                        bottom: rect.bottom - containerRect.top,
                        height: rect.height
                    });
                }

                if (standaloneSection) {
                    const rect = standaloneSection.getBoundingClientRect();
                    elements.push({
                        type: 'standalone-section',
                        element: standaloneSection,
                        top: rect.top - containerRect.top,
                        bottom: rect.bottom - containerRect.top,
                        height: rect.height
                    });
                }

                const footerRect = footer.getBoundingClientRect();
                elements.push({
                    type: 'footer',
                    element: footer,
                    top: footerRect.top - containerRect.top,
                    bottom: footerRect.bottom - containerRect.top,
                    height: footer.offsetHeight
                });

                const segments = [];
                let currentSegment = { start: 0, end: 0, height: 0 };
                let headerHeight = header.offsetHeight;
                currentSegment.height = headerHeight;

                for (let i = 1; i < elements.length; i++) {
                    const element = elements[i];
                    const potentialHeight = element.bottom - currentSegment.start;

                    if (potentialHeight > maxHeight && currentSegment.height > headerHeight) {
                        currentSegment.end = elements[i - 1].bottom;
                        segments.push(currentSegment);

                        currentSegment = {
                            start: currentSegment.end,
                            end: 0,
                            height: element.bottom - currentSegment.end
                        };
                    } else {
                        currentSegment.height = potentialHeight;
                        currentSegment.end = element.bottom;
                    }
                }

                if (currentSegment.height > 0) {
                    currentSegment.end = container.offsetHeight;
                    segments.push(currentSegment);
                }

                button.innerHTML = `<span class="loading"></span> 生成中 (0/${segments.length})...`;

                const buttons = document.querySelector('.save-buttons');
                buttons.style.visibility = 'hidden';

                const images = [];
                for (let i = 0; i < segments.length; i++) {
                    const segment = segments[i];
                    button.innerHTML = `<span class="loading"></span> 生成中 (${i + 1}/${segments.length})...`;

                    const tempContainer = document.createElement('div');
                    tempContainer.style.cssText = `
                        position: absolute;
                        left: -9999px;
                        top: 0;
                        width: ${container.offsetWidth}px;
                        background: white;
                    `;
                    tempContainer.className = 'container';

                    const clonedContainer = container.cloneNode(true);

                    const clonedButtons = clonedContainer.querySelector('.save-buttons');
                    if (clonedButtons) {
                        clonedButtons.style.display = 'none';
                    }

                    tempContainer.appendChild(clonedContainer);
                    document.body.appendChild(tempContainer);

                    await new Promise(resolve => setTimeout(resolve, 100));

                    const canvas = await html2canvas(clonedContainer, {
                        backgroundColor: '#ffffff',
                        scale: scale,
                        useCORS: true,
                        allowTaint: false,
                        imageTimeout: 15000,
                        logging: false,
                        width: container.offsetWidth,
                        height: segment.end - segment.start,
                        x: 0,
                        y: segment.start,
                        windowWidth: window.innerWidth,
                        windowHeight: window.innerHeight
                    });

                    images.push(canvas.toDataURL('image/png', 1.0));

                    document.body.removeChild(tempContainer);
                }

                buttons.style.visibility = 'visible';

                const now = new Date();
                const baseFilename = `TrendRadar_热点新闻分析_${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}_${String(now.getHours()).padStart(2, '0')}${String(now.getMinutes()).padStart(2, '0')}`;

                for (let i = 0; i < images.length; i++) {
                    const link = document.createElement('a');
                    link.download = `${baseFilename}_part${i + 1}.png`;
                    link.href = images[i];
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);

                    await new Promise(resolve => setTimeout(resolve, 100));
                }

                button.innerHTML = `✅ 已保存 ${segments.length} 张图片!`;
                setTimeout(() => {
                    button.innerHTML = originalHTML;
                    button.disabled = false;
                }, 2000);

            } catch (error) {
                console.error('分段保存失败:', error);
                const buttons = document.querySelector('.save-buttons');
                buttons.style.visibility = 'visible';
                button.innerHTML = '❌ 保存失败';
                setTimeout(() => {
                    button.innerHTML = originalHTML;
                    button.disabled = false;
                }, 2000);
            }
        }

        document.addEventListener('DOMContentLoaded', function
            