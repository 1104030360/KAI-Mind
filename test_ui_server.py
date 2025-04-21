#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Simple UI Test Server
Only serves the static files and templates without the full application logic
"""

from flask import Flask, render_template

app = Flask(__name__)
app.config['SECRET_KEY'] = 'test-secret-key'

# Disable the complex imports and just serve the UI
@app.route('/')
def index():
    """Render the main page with new glassmorphism UI"""
    return render_template('FrontEnd.html')

@app.route('/result')
def result():
    """Render the result page"""
    return render_template('result.html')

@app.route('/history')
def history():
    """Render the history page"""
    return render_template('history.html')

@app.route('/generate_cluster')
def generate_cluster():
    """Render the cluster page"""
    return render_template('generate_cluster.html')

@app.route('/manual_input')
def manual_input():
    """Render the manual input page"""
    return render_template('manual_input.html')

@app.route('/gpt_prompt')
def gpt_prompt():
    """Render the GPT prompt page"""
    return render_template('gpt_prompt.html')

@app.route('/chat')
def chat():
    """Render the chat page"""
    return render_template('chat.html')

if __name__ == '__main__':
    print("✨ Starting UI Test Server...")
    print("📍 Access the application at: http://127.0.0.1:5001")
    print("🎨 Testing new glassmorphism UI with liquid background")
    app.run(host='127.0.0.1', port=5001, debug=True)