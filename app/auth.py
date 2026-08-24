from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.staff import Staff
from app.repositories.staff_repository import StaffRepository
from app.security import decode_access_token
import jwt

_bearer = HTTPBearer(auto_error=False)


def get_current_staff(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Staff:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid Authorization Bearer token",
        )
    try:
        staff_id = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired") from None
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token") from None

    staff = StaffRepository(db).get_by_id(staff_id)
    if staff is None:
        raise HTTPException(status_code=401, detail="Unknown staff id")
    return staff


def require_floor_lead(staff: Staff = Depends(get_current_staff)) -> Staff:
    if not staff.is_floor_lead:
        raise HTTPException(status_code=403, detail="Floor Lead role required")
    return staff
