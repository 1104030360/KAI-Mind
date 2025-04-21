"""
Page Routes Blueprint
靜態頁面路由

Handles:
- Homepage entry (home)
- System status check (status)
- Main system page (main/FrontEnd)
- Static page rendering (result, manual_input, cluster, history, chat, system_settings)
"""

from flask import Blueprint, render_template, current_app

# ==================== Blueprint Definition ====================

page_bp = Blueprint('pages', __name__)


# ==================== Entry Flow Routes ====================

@page_bp.route('/')
def home_page():
    """Homepage entry - iOS Liquid Glass landing page"""
    return render_template('home.html')


@page_bp.route('/status')
def status_page():
    """System status check page - displays health check results"""
    return render_template('status.html')


@page_bp.route('/main')
def main_page():
    """Main system page (FrontEnd)"""
    return render_template('FrontEnd.html')


# ==================== Static Page Routes ====================

@page_bp.route('/result')
def result_page():
    """Result page"""
    return render_template('result.html')


@page_bp.route('/manual_input')
def manual_input_page():
    """Manual input page"""
    return render_template('manual_input.html')


# DEPRECATED: GPT Prompt page moved to /system_settings
# @page_bp.route('/gpt_prompt')
# def gpt_prompt_page():
#     """GPT prompt configuration page (DEPRECATED - use /system_settings)"""
#     return render_template('gpt_prompt.html')


@page_bp.route('/generate_cluster')
def generate_cluster_page():
    """Cluster generation page"""
    return render_template('generate_cluster.html')


@page_bp.route('/history')
def history_page():
    """History records page"""
    return render_template('history.html')


@page_bp.route('/chat')
@page_bp.route('/chat_ui')
def chat_page():
    """Helpdesk chat page"""
    return render_template('chat.html')


@page_bp.route('/system_settings')
def system_settings_page():
    """System settings page (unified configuration)"""
    return render_template('system_settings.html')
