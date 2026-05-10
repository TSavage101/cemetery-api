import json
import logging

from flask import current_app
from google import genai

from app.extensions import db
from app.models.tag import Tag

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are an expert startup analyst. Given a startup postmortem, extract 2-5 short, relevant tags.
Tags should classify the failure reason and/or industry.
Choose from or invent tags such as: Timing, Prod-Market Fit, Funding, Execution, Competition,
Regulation, Team, Hardware, B2C, B2B, SaaS, Media, FinTech, HealthTech, Consumer, EdTech, etc.
Respond ONLY with a JSON array of tag name strings. No explanation. No markdown fences.
Example: ["Timing", "B2C", "Media"]
"""


def generate_tags(content: str, startup_name: str = None) -> list[str]:
    """Call Google Gemini to extract tags from a postmortem.

    Returns a list of tag name strings. On any failure, returns []
    gracefully — never crashes the caller.
    """
    try:
        api_key = current_app.config.get("GEMINI_API_KEY")
        if not api_key or api_key.startswith("your-"):
            logger.warning("Gemini API key not configured — skipping tag generation")
            return []

        client = genai.Client(api_key=api_key)

        prompt = f"Startup: {startup_name or 'Unknown'}\n\nPostmortem:\n{content}"

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=SYSTEM_PROMPT + "\n\n" + prompt,
        )

        raw = response.text.strip()

        # Handle possible markdown fences in response
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

        tags = json.loads(raw)
        if isinstance(tags, list) and all(isinstance(t, str) for t in tags):
            return tags[:5]  # Cap at 5

        logger.warning("Gemini returned unexpected format: %s", raw)
        return []

    except Exception as e:
        logger.error("Gemini tag generation failed: %s", e, exc_info=True)
        return []


def upsert_and_link_tags(post, tag_names: list[str]):
    """Clear existing tags on a post, then upsert and link the new ones."""
    post.tags.clear()

    for name in tag_names:
        name = name.strip()
        if not name:
            continue

        tag = Tag.query.filter_by(name=name).first()
        if not tag:
            tag = Tag(name=name)
            db.session.add(tag)

        post.tags.append(tag)

    db.session.commit()
