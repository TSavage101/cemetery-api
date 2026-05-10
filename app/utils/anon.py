from flask import request, abort

# Reserved AI commenter identity — no client header can match this
AI_ANON_ID = "cemetery_ai_roaster"


def get_anon_id() -> str:
    """Extract and validate the X-Anon-Id header from the current request.

    Returns:
        The stripped anon_id string.

    Raises:
        400: If the header is missing or shorter than 4 characters.
    """
    anon_id = request.headers.get("X-Anon-Id")
    if not anon_id or len(anon_id.strip()) < 4:
        abort(400, description="X-Anon-Id header is required (min 4 characters)")
    return anon_id.strip()


def assert_ownership(post_anon_id: str):
    """Abort 403 if the current requester does not own the post.

    Args:
        post_anon_id: The anon_id stored on the post.
    """
    if get_anon_id() != post_anon_id:
        abort(403, description="You do not own this post")
