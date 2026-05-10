import json
import logging

from flask import current_app
from google import genai

logger = logging.getLogger(__name__)

FALLBACK_ROAST = "Even the AI has nothing to say. That's how bad this was."

ROAST_SYSTEM_PROMPT = """
You are a brutally honest, sarcastic startup critic who reviews failed startups.
Your job is to roast the startup postmortem you are given — mock the idea, the execution, 
the founder's decisions, and the sheer audacity of thinking it would work.

Rules:
- Be savage but witty. Think: Simon Cowell meets a burned VC.
- Keep it to 2-4 sentences max. Short, punchy, devastating.
- Do NOT use asterisks, markdown, or formatting. Plain text only.
- Do NOT start with "Oh" or "Well" — be direct and cutting.
- Roast the IDEA and DECISIONS, never attack anyone personally or use slurs.
- End with a one-line punchline that lands like a final nail in a coffin.
"""


def generate_roast(content: str, startup_name: str = None) -> str:
    """Call Gemini to generate a savage roast of a startup postmortem.

    Returns the plain text roast string. On any failure, returns a
    fallback quip — never crashes the caller.
    """
    try:
        api_key = current_app.config.get("GEMINI_API_KEY")
        if not api_key or api_key.startswith("your-"):
            logger.warning("Gemini API key not configured — using fallback roast")
            return FALLBACK_ROAST

        client = genai.Client(api_key=api_key)

        prompt = f"Startup: {startup_name or 'Unknown'}\n\nPostmortem:\n{content}"

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=ROAST_SYSTEM_PROMPT + "\n\n" + prompt,
        )

        roast = response.text.strip()
        if not roast:
            return FALLBACK_ROAST

        return roast

    except Exception as e:
        logger.error("Roast generation failed: %s", e, exc_info=True)
        return FALLBACK_ROAST
