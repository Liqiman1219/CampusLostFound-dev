"""认领申请（Claim）的业务规则：提交、审批通过 / 驳回、确认归还完成。

状态约束：
  启事 published →（提交申请）不变 →（通过一条）claiming →（确认归还）completed
  每条申请 pending → approved / rejected，approved → completed
作者：李其蔓 2024214355（班级号 13002403）
"""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Claim, Item, User, utcnow
from ..schemas import ClaimIn


def load_claim(db: Session, claim_id: int) -> Claim | None:
    stmt = (
        select(Claim)
        .where(Claim.id == claim_id)
        .options(
            selectinload(Claim.item),
            selectinload(Claim.item).selectinload(Item.owner),
            selectinload(Claim.applicant),
        )
    )
    return db.scalars(stmt).unique().first()


def list_claims_of_item(db: Session, item: Item, viewer: User) -> list[Claim]:
    if not (viewer.is_admin or item.owner_id == viewer.id):
        raise PermissionError("只有发布者或管理员可以查看全部认领申请")
    stmt = (
        select(Claim)
        .where(Claim.item_id == item.id)
        .options(selectinload(Claim.item), selectinload(Claim.applicant))
        .order_by(Claim.created_at.desc(), Claim.id.desc())
    )
    return list(db.scalars(stmt).unique())


def list_my_claims(db: Session, user: User) -> list[Claim]:
    stmt = (
        select(Claim)
        .where(Claim.applicant_id == user.id)
        .options(selectinload(Claim.item), selectinload(Claim.applicant))
        .order_by(Claim.created_at.desc(), Claim.id.desc())
    )
    return list(db.scalars(stmt).unique())


def apply_claim(db: Session, item: Item, applicant: User, data: ClaimIn) -> Claim:
    if applicant.id == item.owner_id:
        raise ValueError("不能认领自己发布的启事")
    if item.status != "published":
        reasons = {
            "claiming": "该启事已有认领人，正在等待归还完成",
            "completed": "该启事已完成归还",
            "closed": "该启事已下架，不再接受申请",
        }
        detail = reasons.get(item.status)
        if detail:
            raise ValueError(f"该启事当前不接受认领申请：{detail}")
        raise ValueError("该启事当前不接受认领申请，请查看其他尚在展示中的启事")
    existing = db.scalars(
        select(Claim).where(
            Claim.item_id == item.id,
            Claim.applicant_id == applicant.id,
            Claim.status.in_(("pending", "approved")),
        )
    ).first()
    if existing:
        raise ValueError("你已提交过申请，请等待处理")
    claim = Claim(item_id=item.id, applicant_id=applicant.id, note=(data.note or "").strip(), status="pending")
    db.add(claim)
    db.commit()
    return load_claim(db, claim.id)


def _require_decision_right(actor: User, claim: Claim) -> None:
    item = claim.item
    if not (actor.is_admin or item.owner_id == actor.id):
        raise PermissionError("只有启事发布者或管理员可以处理认领申请")


def approve_claim(db: Session, actor: User, claim_id: int) -> Claim:
    claim = load_claim(db, claim_id)
    if not claim:
        raise LookupError("认领申请不存在")
    _require_decision_right(actor, claim)
    if claim.status != "pending":
        raise ValueError("该申请已处理，不能重复审批")
    item = claim.item
    if item.status != "published":
        raise ValueError("启事当前状态不允许通过认领")
    now = utcnow()
    claim.status = "approved"
    claim.decided_at = now
    item.status = "claiming"
    # 同一启事下其他待处理申请自动驳回
    others = db.scalars(
        select(Claim).where(Claim.item_id == item.id, Claim.id != claim.id, Claim.status == "pending")
    ).all()
    for other in others:
        other.status = "rejected"
        other.decided_at = now
    db.commit()
    return load_claim(db, claim_id)


def reject_claim(db: Session, actor: User, claim_id: int) -> Claim:
    claim = load_claim(db, claim_id)
    if not claim:
        raise LookupError("认领申请不存在")
    _require_decision_right(actor, claim)
    if claim.status != "pending":
        raise ValueError("只有待处理的申请可以驳回")
    claim.status = "rejected"
    claim.decided_at = utcnow()
    db.commit()
    return load_claim(db, claim_id)


def complete_claim(db: Session, actor: User, claim_id: int) -> Claim:
    claim = load_claim(db, claim_id)
    if not claim:
        raise LookupError("认领申请不存在")
    _require_decision_right(actor, claim)
    if claim.status != "approved":
        raise ValueError("只有已通过的申请才能确认归还完成")
    item = claim.item
    if item.status != "claiming":
        raise ValueError("启事当前状态不允许确认完成")
    claim.status = "completed"
    claim.decided_at = utcnow()
    item.status = "completed"
    db.commit()
    return load_claim(db, claim_id)
