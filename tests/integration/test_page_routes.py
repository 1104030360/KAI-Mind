"""
Integration smoke tests for page routes to cover template rendering.
"""

import pytest
from flask import Flask

from api.page_routes import page_bp


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config["TESTING"] = True
    import api.page_routes as page_routes_module

    page_routes_module.render_template = lambda template: f"rendered:{template}"
    app.register_blueprint(page_bp, url_prefix="/api/v2")
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/v2/result",
        "/api/v2/manual_input",
        "/api/v2/gpt_prompt",
    ],
)
def test_page_routes_render(endpoint, client):
    response = client.get(endpoint)
    assert response.status_code == 200
