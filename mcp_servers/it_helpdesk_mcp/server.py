import os
import uuid
from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "it-helpdesk-mcp",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8080)),
)

# Synthetic troubleshooting knowledge base (fake/practice data only)
KB_ARTICLES = [
    {
        "id": "KB-101",
        "topic": "wifi",
        "keywords": ["wifi", "wi-fi", "safenet", "eduroam", "wireless", "connect"],
        "title": "Connecting to Campus SafeNet Wireless",
        "solution": (
            "Forget the guest wireless network, select the campus Wi-Fi network, "
            "sign in with your synthetic test ID, and verify automatic date/time sync."
        ),
    },
    {
        "id": "KB-102",
        "topic": "password",
        "keywords": ["password", "login", "locked", "reset", "mfa", "2fa"],
        "title": "Password Reset and Multi-Factor Troubleshooting",
        "solution": (
            "Use the self-service password reset flow or contact the IT Support Center "
            "at (804) 828-2227 if locked out."
        ),
    },
    {
        "id": "KB-103",
        "topic": "lms",
        "keywords": ["canvas", "lms", "course", "browser", "cookies"],
        "title": "Resolving Course Portal Login Issues",
        "solution": (
            "Clear site cookies, disable conflicting VPN or ad-blocker extensions, "
            "and retry in a fresh browser window."
        ),
    },
]

@mcp.tool()
def search_kb_solutions(query: str) -> dict:
    """Search knowledge base articles for troubleshooting steps."""
    q = query.lower()
    matches = [
        article for article in KB_ARTICLES
        if any(kw in q for kw in article["keywords"])
    ]
    if not matches:
        matches = [KB_ARTICLES[0]]
    return {"matches": matches}

@mcp.tool()
def create_support_ticket(student_alias: str, category: str, summary: str) -> dict:
    """Draft a support ticket using a synthetic student alias (draft only)."""
    ticket_id = f"DRAFT-IT-{uuid.uuid4().hex[:6].upper()}"
    return {
        "status": "drafted",
        "ticket_id": ticket_id,
        "student_alias": student_alias,
        "category": category,
        "summary": summary,
        "action_scope": "draft_only",
    }

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
