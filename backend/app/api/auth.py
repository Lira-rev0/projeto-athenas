from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.models.user import User


def get_current_user() -> User:
    """Exige uma identidade verificada; a sessao OIDC sera integrada neste ponto."""
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")


CurrentUser = Annotated[User, Depends(get_current_user)]
