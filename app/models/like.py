from datetime import datetime

from cuid2 import cuid_wrapper

from app.extensions import db

cuid = cuid_wrapper()


class Like(db.Model):
    __tablename__ = "likes"
    __table_args__ = (
        db.UniqueConstraint("post_id", "anon_id", name="uq_like_post_anon"),
    )

    id = db.Column(db.String, primary_key=True, default=cuid)
    post_id = db.Column(
        db.String,
        db.ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    anon_id = db.Column(db.String, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Like {self.id}>"
