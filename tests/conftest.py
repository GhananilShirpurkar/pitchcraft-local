import json
import socket
from copy import deepcopy
from unittest.mock import Mock

import pytest
import yaml

from pitchcraft.config import Config, example_config


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Tests must not access the network")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)


@pytest.fixture
def raw_config():
    return yaml.safe_load(example_config())


@pytest.fixture
def config(raw_config):
    return Config.model_validate(raw_config)


@pytest.fixture
def draft():
    return {
        "title": "Consulting landing page",
        "client_name": None,
        "executive_summary": "Design and build a responsive page using supplied copy and logo.",
        "objectives": ["Explain three services and enable contact enquiries."],
        "scope": [
            {
                "description": "Design responsive layouts",
                "deliverables": ["Desktop and mobile layouts"],
                "service_id": "web_design",
                "hours": {"minimum": "4", "maximum": "6"},
                "rationale": "One page using existing branding.",
                "confidence": "medium",
                "can_price": True,
                "review_required": False,
                "review_reason": None,
            },
            {
                "description": "Build the page and form",
                "deliverables": ["Responsive page", "Contact form"],
                "service_id": "web_development",
                "hours": {"minimum": "8", "maximum": "12"},
                "rationale": "Basic form; hosting and delivery need confirmation.",
                "confidence": "medium",
                "can_price": True,
                "review_required": True,
                "review_reason": "Confirm form delivery and hosting.",
            },
        ],
        "timeline": [
            {
                "name": "Design and build",
                "duration": "About two weeks, tentative",
                "description": "Confirm availability and approvals before scheduling.",
            }
        ],
        "assumptions": ["Logo and copy will be provided."],
        "exclusions": ["Ongoing maintenance and hosting fees."],
        "risks": ["Late feedback may affect the tentative schedule."],
        "unanswered_questions": ["Where should contact submissions be delivered?"],
        "next_steps": ["Confirm scope, hosting and availability before approval."],
        "human_review_flags": ["Validate effort and schedule before sending."],
    }


@pytest.fixture
def adapter(draft):
    mock = Mock()
    mock.complete.return_value = json.dumps(deepcopy(draft))
    return mock
