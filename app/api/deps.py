"""Dependencies shared by the hazard routers."""

from typing import Annotated

from fastapi import Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.service.rainfall.districts import DISTRICTS

DbSession = Annotated[Session, Depends(get_session)]


def known_district(district: Annotated[str, Path()]) -> str:
    district = district.lower()
    if district not in DISTRICTS:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Unknown district. Known: {sorted(DISTRICTS)}"
        )
    return district


District = Annotated[str, Depends(known_district)]
