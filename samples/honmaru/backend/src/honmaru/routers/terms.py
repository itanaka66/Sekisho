"""Terms endpoint: GET /api/terms?taxonomy="""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_db
from ..models import Term
from ..schemas import TermListResponse, TermOut

router = APIRouter(prefix="/api/terms", tags=["terms"])


@router.get("", response_model=TermListResponse)
async def list_terms(
    db: Annotated[AsyncSession, Depends(get_db)],
    taxonomy: Annotated[str, Query(max_length=50)],
) -> TermListResponse:
    result = await db.execute(select(Term).where(Term.taxonomy == taxonomy).order_by(Term.name))
    terms = list(result.scalars().all())
    return TermListResponse(
        items=[TermOut.model_validate(t) for t in terms],
        taxonomy=taxonomy,
    )
