from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from backend.app.models.app_config import AppSetting, LLMConfig, STTConfig


def get_active_llm(db: Session) -> LLMConfig | None:
    return db.query(LLMConfig).filter_by(is_active=True).first()


def get_active_stt(db: Session) -> STTConfig | None:
    return db.query(STTConfig).filter_by(is_active=True).first()


def upsert_llm(
    db: Session,
    provider_type: str,
    config_json: str,
    prompt_template: str | None,
) -> LLMConfig:
    db.query(LLMConfig).update({"is_active": False})
    cfg = LLMConfig(
        provider_type=provider_type,
        config_json=config_json,
        prompt_template=prompt_template,
        is_active=True,
        updated_at=datetime.utcnow(),
    )
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return cfg


def upsert_stt(db: Session, provider_type: str, config_json: str) -> STTConfig:
    db.query(STTConfig).update({"is_active": False})
    cfg = STTConfig(
        provider_type=provider_type,
        config_json=config_json,
        is_active=True,
        updated_at=datetime.utcnow(),
    )
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return cfg


def get_setting(db: Session, key: str) -> str | None:
    row = db.get(AppSetting, key)
    return row.value if row else None


def set_setting(db: Session, key: str, value: str) -> None:
    row = db.get(AppSetting, key)
    if row:
        row.value = value
        row.updated_at = datetime.utcnow()
    else:
        db.add(AppSetting(key=key, value=value, updated_at=datetime.utcnow()))
    db.commit()
