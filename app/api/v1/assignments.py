from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db
from app.core.guards import require_role
from app.models.enums import AssignmentStatus, UserRole
from app.models.job_assignment import JobAssignment
from app.models.user import User
from app.schemas.assignment import AssignmentResponse
from app.services.assignments import cancel_assignment, complete_assignment, accept_assignment, list_assignments_for_employer, list_assignments_for_worker, reject_assignment , start_assignment
from app.services.employers import get_employer_profile_by_user_id
from app.services.workers import get_worker_profile_by_user_id

router = APIRouter(prefix="/assignments", tags=["assignments"])


def _get_assignment_or_404(db: Session, assignment_id: int) -> JobAssignment:
    assignment = db.get(JobAssignment, assignment_id)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment


@router.get("/me", response_model=list[AssignmentResponse])
def my_assignments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == UserRole.WORKER:
        worker_profile = get_worker_profile_by_user_id(db, current_user.id)
        if worker_profile is None:
            raise HTTPException(status_code=404, detail="Worker profile not found")
        return list_assignments_for_worker(db, worker_profile.id)

    if current_user.role == UserRole.EMPLOYER:
        employer_profile = get_employer_profile_by_user_id(db, current_user.id)
        if employer_profile is None:
            raise HTTPException(status_code=404, detail="Employer profile not found")
        return list_assignments_for_employer(db, employer_profile.id)

    return []

@router.post("/{assignment_id}/accept", response_model=AssignmentResponse)
def accept_my_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assignment = _get_assignment_or_404(db, assignment_id)

    if current_user.role == UserRole.WORKER:
        worker_profile = get_worker_profile_by_user_id(db, current_user.id)
        if worker_profile is None or assignment.worker_profile_id != worker_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")
        return accept_assignment(db, assignment, actor_role="worker")

    if current_user.role in (UserRole.EMPLOYER, UserRole.ADMIN):
        if current_user.role != UserRole.ADMIN:
            employer_profile = get_employer_profile_by_user_id(db, current_user.id)
            if employer_profile is None:
                raise HTTPException(status_code=404, detail="Employer profile not found")
            if assignment.job.employer_profile_id != employer_profile.id:
                raise HTTPException(status_code=403, detail="Not allowed")
        return accept_assignment(db, assignment, actor_role="employer")

    raise HTTPException(status_code=403, detail="Not allowed")



@router.post("/{assignment_id}/reject", response_model=AssignmentResponse)
def reject_my_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assignment = _get_assignment_or_404(db, assignment_id)

    if current_user.role == UserRole.WORKER:
        worker_profile = get_worker_profile_by_user_id(db, current_user.id)
        if worker_profile is None or assignment.worker_profile_id != worker_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")
        return reject_assignment(db, assignment, actor_role="worker")

    if current_user.role in (UserRole.EMPLOYER, UserRole.ADMIN):
        employer_profile = None
        if current_user.role != UserRole.ADMIN:
            employer_profile = get_employer_profile_by_user_id(db, current_user.id)
            if employer_profile is None:
                raise HTTPException(status_code=404, detail="Employer profile not found")
            if assignment.job.employer_profile_id != employer_profile.id:
                raise HTTPException(status_code=403, detail="Not allowed")
        return reject_assignment(db, assignment, actor_role="employer")

    raise HTTPException(status_code=403, detail="Not allowed")



@router.post("/{assignment_id}/start", response_model=AssignmentResponse)
def start_my_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assignment = _get_assignment_or_404(db, assignment_id)

    if current_user.role == UserRole.WORKER:
        worker_profile = get_worker_profile_by_user_id(db, current_user.id)
        if worker_profile is None or assignment.worker_profile_id != worker_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")
    elif current_user.role == UserRole.EMPLOYER:
        employer_profile = get_employer_profile_by_user_id(db, current_user.id)
        if employer_profile is None:
            raise HTTPException(status_code=404, detail="Employer profile not found")
        if assignment.job.employer_profile_id != employer_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")

    return start_assignment(db, assignment)


@router.post("/{assignment_id}/complete", response_model=AssignmentResponse)
def complete_my_assignment(
    assignment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assignment = _get_assignment_or_404(db, assignment_id)

    if current_user.role == UserRole.WORKER:
        worker_profile = get_worker_profile_by_user_id(db, current_user.id)
        if worker_profile is None or assignment.worker_profile_id != worker_profile.id:
            raise HTTPException(status_code=403, detail="Not allowed")
    elif current_user.role == UserRole.EMPLOYER:
        employer_profile = get_employer_profile_by_user_id(db, current_user.id)
        if employer_profile is None:
            raise HTTPException(status_code=404, detail="Employer profile not found")
        if assignment.job.employer_profile_id != employer_profile.id:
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