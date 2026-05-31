from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.core.guards import require_role
from app.models.enums import AssignmentStatus, UserRole
from app.models.job_assignment import JobAssignment
from app.models.user import User
from app.schemas.assignment import AssignmentResponse
from app.services.assignments import cancel_assignment, complete_assignment, accept_assignment, reject_assignment

router = APIRouter(prefix="/assignments", tags=["assignments"])


def _get_assignment_or_404(db: Session, assignment_id: int) -> JobAssignment:
    assignment = db.get(JobAssignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment


@router.post("/{assignment_id}/accept", response_model=AssignmentResponse)
def accept_my_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.ADMIN)
    assignment = _get_assignment_or_404(db, assignment_id)

    if current_user.role != UserRole.ADMIN:
        # worker can only accept their own assignment
        worker_profile = getattr(current_user, "worker_profile", None)
        if worker_profile is None or assignment.worker_profile_id != worker_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")

    return accept_assignment(db, assignment)


@router.post("/{assignment_id}/reject", response_model=AssignmentResponse)
def reject_my_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.ADMIN)
    assignment = _get_assignment_or_404(db, assignment_id)

    if current_user.role != UserRole.ADMIN:
        worker_profile = getattr(current_user, "worker_profile", None)
        if worker_profile is None or assignment.worker_profile_id != worker_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")

    return reject_assignment(db, assignment)


@router.post("/{assignment_id}/complete", response_model=AssignmentResponse)
def complete_my_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.EMPLOYER, UserRole.ADMIN)
    assignment = _get_assignment_or_404(db, assignment_id)

    if current_user.role == UserRole.WORKER:
        worker_profile = getattr(current_user, "worker_profile", None)
        if worker_profile is None or assignment.worker_profile_id != worker_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")

    return complete_assignment(db, assignment)


@router.post("/{assignment_id}/cancel", response_model=AssignmentResponse)
def cancel_my_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, UserRole.WORKER, UserRole.EMPLOYER, UserRole.ADMIN)
    assignment = _get_assignment_or_404(db, assignment_id)
    return cancel_assignment(db, assignment)