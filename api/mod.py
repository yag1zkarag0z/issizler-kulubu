"""Run locally as an operator: python -m api.mod username"""

import sys

from .models import Session, User, Login, Verified, LinkGoogle, PROD

if __name__ == "__main__":
    with Session.begin() as db:
        user = db.query(User).filter_by(name=sys.argv[1]).one()
        grant = "--revoke" not in sys.argv
        if (
            grant
            and PROD
            and not (
                db.get(Verified, user.id)
                or db.query(LinkGoogle).filter_by(user=user.id).first()
                or user.subject
            )
        ):
            raise SystemExit("Önce hesabın e-postasını doğrula.")
        user.mod = grant
        db.query(Login).filter_by(user=user.id).delete()
        print("Yetki verildi" if grant else "Yetki kaldırıldı", user.name)
