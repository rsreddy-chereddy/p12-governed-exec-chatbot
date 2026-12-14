from langchain_core.language_models import FakeListChatModel

from aicommon import AuditLogger
from app.authz import Authz
from app.chatbot import ExecChatbot
from app.memory import GovernedMemory
from app.tools import GovernedTools


def test_fga_relationships():
    a = Authz()
    assert a.check("ceo", "reader", "document:board_memo_q4.md")
    assert not a.check("head_south", "reader", "document:board_memo_q4.md")
    assert a.allowed_regions("head_south") == ["south"]


def test_row_level_security_on_metrics():
    t = GovernedTools(Authz())
    assert t.ticket_metrics("head_south", region="north")["error"]
    m = t.ticket_metrics("head_south")
    assert m["regions_included"] == ["south"] and m["rows"][0]["escalations"] == 2


def test_board_memo_hidden_from_regional_head(tmp_path):
    bot = ExecChatbot(FakeListChatModel(responses=['{"tools": ["docs"], "refuse": false}', "No access"]),
                      GovernedTools(Authz()), GovernedMemory(), AuditLogger(str(tmp_path / "a.jsonl")))
    bot.ask("head_south", "What did the board decide about the UPI outage?")
    assert "board_memo_q4.md" not in str(bot.audit.path.read_text())


def test_memory_erasure_and_redaction():
    m = GovernedMemory()
    m.add("ceo", "call me on 9876543210")
    assert "<PHONE>" in m.export("ceo")[0]
    assert m.erase("ceo") == 1 and m.export("ceo") == []
