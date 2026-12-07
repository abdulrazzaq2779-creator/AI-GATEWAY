from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_roles
from ..models import Role, Team, User
from ..schemas import TeamCreate, TeamOut, UserOut, UserUpdate

router = APIRouter(tags=["users"])


@router.get("/users/me", response_model=UserOut)
def read_me(user: User = Depends(get_current_user)):
    return user


@router.get("/users", response_model=list[UserOut])
def list_users(
    user: User = Depends(require_roles(Role.manager, Role.admin)),
    db: Session = Depends(get_db),
):
    query = select(User).order_by(User.id)
    if user.role == Role.manager:
        if user.team_id is None:
            return [user]
        query = query.where(User.team_id == user.team_id)
    return db.scalars(query).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    data: UserUpdate,
    _: User = Depends(require_roles(Role.admin)),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="User not found")

    changes = data.model_dump(exclude_unset=True)
    if changes.get("team_id") is not None and not db.get(Team, changes["team_id"]):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Team not found")
    for field, value in changes.items():
        setattr(target, field, value)
    db.commit()
    db.refresh(target)
    return target


@router.post("/teams", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
def create_team(
    data: TeamCreate,
    _: User = Depends(require_roles(Role.admin)),
    db: Session = Depends(get_db),
):
    if db.scalar(select(Team).where(Team.name == data.name)):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Team name already exists")
    team = Team(name=data.name)
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


@router.get("/teams", response_model=list[TeamOut])
def list_teams(
    user: User = Depends(require_roles(Role.manager, Role.admin)),
    db: Session = Depends(get_db),
):
    query = select(Team).order_by(Team.id)
    if user.role == Role.manager:
        query = query.where(Team.id == user.team_id)
    return db.scalars(query).all()