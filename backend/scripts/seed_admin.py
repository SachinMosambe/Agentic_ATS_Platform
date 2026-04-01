import uuid

from sqlalchemy import create_engine, text

from app.core.config import settings
DEFAULT_ADMIN_HASHED_PASSWORD = (
    "$argon2id$v=19$m=65540,t=3,p=4$bXk0YzQ2OTI0YjEyODYxZQ$TRFOxyXmDVlXYuTDm8d4kA"
)


def main() -> None:
    engine = create_engine(settings.DATABASE_URL_SYNC, pool_pre_ping=True)
    admin_email = "admin@ats.com"
    recruiter_id = str(uuid.uuid4())
    pw_hash = DEFAULT_ADMIN_HASHED_PASSWORD

    with engine.connect() as conn:
        with conn.begin():
            conn.execute(
                text(
                    """
                    INSERT INTO recruiters (id, user_name, email, hashed_password, is_active, is_admin)
                    VALUES (:id, :user_name, :email, :hp, true, true)
                    ON CONFLICT (email) DO NOTHING
                    """
                ),
                {"id": recruiter_id, "user_name": "Admin", "email": admin_email, "hp": pw_hash},
            )

        row = conn.execute(
            text("select id, email, is_active, is_admin from recruiters where email = :e"),
            {"e": admin_email},
        ).fetchone()
        print("seed_admin_result=", dict(row._mapping) if row else None)


if __name__ == "__main__":
    main()

