"""SQLAlchemy 2.0 ORM models for Honmaru."""

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(255), unique=True)
    display_name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    posts: Mapped[list["Post"]] = relationship(back_populates="author")


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4
    )
    slug: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(1000))
    body_html: Mapped[str] = mapped_column(Text, default="")
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("authors.id"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="publish", index=True)
    wp_post_id: Mapped[int | None] = mapped_column(nullable=True, unique=True)

    author: Mapped["Author | None"] = relationship(back_populates="posts")
    meta: Mapped[list["PostMeta"]] = relationship(
        back_populates="post", cascade="all, delete-orphan"
    )
    post_terms: Mapped[list["PostTerm"]] = relationship(
        back_populates="post", cascade="all, delete-orphan"
    )
    media: Mapped[list["Media"]] = relationship(back_populates="post")


class PostMeta(Base):
    __tablename__ = "post_meta"

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE")
    )
    key: Mapped[str] = mapped_column(String(255))
    value: Mapped[str | None] = mapped_column(Text, nullable=True)

    post: Mapped["Post"] = relationship(back_populates="meta")


class Term(Base):
    __tablename__ = "terms"
    __table_args__ = (UniqueConstraint("slug", "taxonomy"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(255))
    taxonomy: Mapped[str] = mapped_column(String(50))

    post_terms: Mapped[list["PostTerm"]] = relationship(back_populates="term")


class PostTerm(Base):
    __tablename__ = "post_terms"

    post_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True
    )
    term_id: Mapped[int] = mapped_column(ForeignKey("terms.id"), primary_key=True)

    post: Mapped["Post"] = relationship(back_populates="post_terms")
    term: Mapped["Term"] = relationship(back_populates="post_terms")


class Media(Base):
    __tablename__ = "media"

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("posts.id"), nullable=True
    )
    url: Mapped[str] = mapped_column(String(2048))
    alt_text: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)

    post: Mapped["Post | None"] = relationship(back_populates="media")
