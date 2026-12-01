from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.database import get_session
from app.models import (
    LoginRequest,
    PasswordChangeRequest,
    Station,
    UserAccount,
    UserCreateRequest,
    utcnow,
)
from app.security.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    require_admin_user,
    verify_password,
)


auth_router = APIRouter(prefix="/api/v1")


@auth_router.post("/auth/login")
def login(body: LoginRequest, session: Session = Depends(get_session)) -> Dict[str, Any]:
    username = body.username.strip().lower()
    user = session.exec(select(UserAccount).where(UserAccount.username == username)).first()
    if not user or not user.is_active or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha incorretos.",
        )

    user.last_login = utcnow()
    session.add(user)
    session.commit()
    session.refresh(user)

    token = create_access_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "station_id": user.station_id,
        },
    }


@auth_router.get("/auth/me")
def me(current_user: UserAccount = Depends(get_current_user)) -> Dict[str, Any]:
    return {
        "id": current_user.id,
        "username": current_user.username,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "station_id": current_user.station_id,
    }


@auth_router.post("/auth/change-password")
def change_my_password(
    body: PasswordChangeRequest,
    current_user: UserAccount = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    if not verify_password(body.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="A senha atual informada está incorreta.")
    if len(body.new_password.strip()) < 6:
        raise HTTPException(status_code=400, detail="A nova senha deve ter pelo menos 6 caracteres.")

    current_user.password_hash = hash_password(body.new_password.strip())
    session.add(current_user)
    session.commit()
    return {"status": "ok", "message": "Senha alterada com sucesso."}


@auth_router.get("/users")
def list_users(
    _: UserAccount = Depends(require_admin_user),
    session: Session = Depends(get_session),
) -> List[Dict[str, Any]]:
    users = session.exec(select(UserAccount)).all()
    stations_map = {s.id: s.name for s in session.exec(select(Station)).all()}
    return [
        {
            "id": u.id,
            "username": u.username,
            "full_name": u.full_name,
            "role": u.role,
            "station_id": u.station_id,
            "station_name": stations_map.get(u.station_id) if u.station_id else "Todos os Postos (Carteira Completa)",
            "is_active": u.is_active,
            "last_login": u.last_login,
            "created_at": u.created_at,
        }
        for u in users
    ]


@auth_router.post("/users")
def create_user(
    body: UserCreateRequest,
    _: UserAccount = Depends(require_admin_user),
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    uname = body.username.strip().lower()
    if len(uname) < 3 or len(body.password.strip()) < 6:
        raise HTTPException(status_code=400, detail="Usuário (mín. 3 letras) e senha (mín. 6 caracteres) são obrigatórios.")
    if session.exec(select(UserAccount).where(UserAccount.username == uname)).first():
        raise HTTPException(status_code=400, detail=f"O login '{uname}' já está cadastrado.")

    role = body.role.strip().upper()
    if role not in ("ADMIN", "VIEWER"):
        role = "VIEWER"

    new_u = UserAccount(
        username=uname,
        full_name=body.full_name.strip() or uname,
        password_hash=hash_password(body.password.strip()),
        role=role,
        station_id=body.station_id if role == "VIEWER" else None,
        is_active=True,
    )
    session.add(new_u)
    session.commit()
    session.refresh(new_u)
    return {"id": new_u.id, "username": new_u.username, "role": new_u.role}


@auth_router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    current_user: UserAccount = Depends(require_admin_user),
    session: Session = Depends(get_session),
) -> Dict[str, Any]:
    target = session.get(UserAccount, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    if target.id == current_user.id:
        raise HTTPException(status_code=400, detail="Você não pode excluir o seu próprio usuário conectado.")
    session.delete(target)
    session.commit()
    return {"deleted": True, "user_id": user_id}
