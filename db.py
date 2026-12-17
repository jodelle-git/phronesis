"""Données : modèles, connexion, lecture en cache, écriture et journal des modifications."""
import os
from contextlib import contextmanager
from datetime import datetime, date, timedelta, timezone

import pandas as pd
import streamlit as st
from sqlalchemy import (create_engine, text, Column, Integer, String, Float, Boolean, Date,
                        DateTime, Text, ForeignKey)
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()
CAMEROUN = timezone(timedelta(hours=1))


def now():
    return datetime.now(CAMEROUN).replace(tzinfo=None, microsecond=0)


def today():
    return now().date()


def is_real():
    """APP_MODE = "reel" : espace de la mairie, sans aucune donnée fictive."""
    return str(secret("APP_MODE", "demo")).strip().lower() in ("reel", "réel", "real")


def secret(key, default=None):
    v = os.environ.get(key)
    if v:
        return v
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


class Sector(Base):
    __tablename__ = "sectors"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False)


class Domain(Base):
    __tablename__ = "domains"
    id = Column(Integer, primary_key=True)
    name = Column(String(160), nullable=False)
    sector_id = Column(Integer, ForeignKey("sectors.id"))


class Programme(Base):
    __tablename__ = "programmes"
    id = Column(Integer, primary_key=True)
    name = Column(String(160), unique=True, nullable=False)
    is_support = Column(Boolean, default=False)


class Locality(Base):
    __tablename__ = "localities"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False)
    kind = Column(String(20), default="Quartier")  # Quartier, Bloc, Village


class Partner(Base):
    __tablename__ = "partners"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False)
    kind = Column(String(60), default="")


class Provider(Base):
    __tablename__ = "providers"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), unique=True, nullable=False)
    activity = Column(String(120), default="")


class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")
    sector_id = Column(Integer, ForeignKey("sectors.id"))
    domain_id = Column(Integer, ForeignKey("domains.id"), nullable=True)
    kind = Column(String(12), default="Réalisation")  # Réalisation (travaux) ou Action (démarche)
    programme_id = Column(Integer, ForeignKey("programmes.id"))
    locality_id = Column(Integer, ForeignKey("localities.id"))
    status = Column(String(20), default="Identifié")
    progress = Column(Integer, default=0)
    deadline = Column(Date, nullable=True)
    pia_year = Column(Integer, nullable=True)
    pia_month = Column(Integer, nullable=True)
    porteur = Column(String(120), default="")
    funding_label = Column(String(80), default="")  # simple étiquette, jamais un montant
    est_cost = Column(Integer, nullable=True)       # coût estimatif indicatif (lecture seule, jamais additionné)
    indicator_name = Column(String(160), default="")
    indicator_unit = Column(String(40), default="")
    indicator_target = Column(Float, nullable=True)
    indicator_value = Column(Float, nullable=True)
    provider_id = Column(Integer, ForeignKey("providers.id"), nullable=True)
    provider_start = Column(Date, nullable=True)
    provider_end = Column(Date, nullable=True)
    provider_state = Column(String(30), default="")
    created_at = Column(DateTime, default=now)
    updated_at = Column(DateTime, default=now)


class ProjectPartner(Base):
    __tablename__ = "project_partners"
    project_id = Column(Integer, ForeignKey("projects.id"), primary_key=True)
    partner_id = Column(Integer, ForeignKey("partners.id"), primary_key=True)


class ProgressLog(Base):
    __tablename__ = "progress_logs"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), index=True)
    logged_at = Column(DateTime, default=now)
    progress = Column(Integer)
    status = Column(String(20))
    note = Column(Text, default="")


class ActivityCount(Base):
    """Compteurs d'activité courante (état civil...). Totaux mensuels uniquement, aucune donnée personnelle."""
    __tablename__ = "activity_counts"
    id = Column(Integer, primary_key=True)
    year = Column(Integer, index=True)
    month = Column(Integer)
    rubric = Column(String(80))
    value = Column(Integer, default=0)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    ts = Column(DateTime, default=now)
    action = Column(String(60))
    detail = Column(Text, default="")


REF = {"domain": Domain, "sector": Sector, "programme": Programme, "locality": Locality,
       "partner": Partner, "provider": Provider}
REF_FK = {"domain": "domain_id", "sector": "sector_id", "programme": "programme_id", "locality": "locality_id",
          "provider": "provider_id"}

STATUSES = ["Identifié", "Priorisé", "Programmé", "En cours", "Réceptionné", "Suspendu"]
RUBRICS = ["Actes de naissance", "Mariages célébrés", "Locations de salles", "Décès constatés"]


def status_label(status, kind):
    """Une action (démarche) est « Réalisée » ; une réalisation (travaux) est « Réceptionnée »."""
    return "Réalisé" if (status == "Réceptionné" and kind == "Action") else status


def _clean_url(url):
    """Nettoie une adresse de base : espaces, guillemets, préfixe « psql », mot de passe à caractères spéciaux."""
    from urllib.parse import quote, unquote
    u = (url or "").strip().strip("\"'").strip()
    if u.lower().startswith("psql "):
        u = u[5:].strip().strip("\"'").strip()
    for old in ("postgresql+psycopg2://", "postgresql://", "postgres://"):
        if u.startswith(old):
            rest = u[len(old):]
            if "@" in rest:
                cred, host = rest.rsplit("@", 1)
                if ":" in cred:
                    user, pw = cred.split(":", 1)
                    cred = quote(unquote(user), safe="") + ":" + quote(unquote(pw), safe="")
                rest = cred + "@" + host
            return "postgresql+psycopg2://" + rest
    return u


def config_report():
    """Diagnostic SANS secret : indique seulement ce qui est présent et si le format est plausible."""
    from sqlalchemy.engine import make_url
    h = str(secret("MAYOR_PASSWORD_HASH") or "").strip()
    raw = secret("DATABASE_URL")
    rep = {"hash_present": bool(h), "hash_len": len(h), "hash_prefix_ok": h.startswith("$2"),
           "db_set": bool(raw), "db_kind": "sqlite", "db_ok": True, "db_hint": ""}
    if raw:
        u = _clean_url(raw)
        try:
            make_url(u)
            rep["db_kind"] = "postgres" if u.startswith("postgresql") else "autre"
            rep["db_ok"] = u.startswith("postgresql")
            if not rep["db_ok"]:
                rep["db_hint"] = "L'adresse doit commencer par postgresql://"
        except Exception:
            rep["db_ok"] = False
            r = str(raw)
            hints = []
            if not r.strip().lower().startswith(("postgres", "psql")): hints.append("elle ne commence pas par postgresql://")
            if "(" in r or ")" in r: hints.append("elle contient des parenthèses (texte d'exemple non remplacé ?)")
            if " " in r.strip(): hints.append("elle contient des espaces")
            rep["db_hint"] = "; ".join(hints) or "format non reconnu"
    return rep


@st.cache_resource(show_spinner=False)
def get_engine():
    raw = secret("DATABASE_URL")
    url = _clean_url(raw) if raw else "sqlite:///phronesis_commune.db"
    kw = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        kw["connect_args"] = {"check_same_thread": False}
    else:
        kw.update(pool_size=3, max_overflow=2, pool_recycle=240)
    eng = create_engine(url, **kw)
    Base.metadata.create_all(eng)
    return eng


@contextmanager
def session():
    s = sessionmaker(bind=get_engine(), expire_on_commit=False)()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def audit(s, action, detail=""):
    s.add(AuditLog(ts=now(), action=action, detail=detail[:500]))


def log_event(action, detail=""):
    try:
        with session() as s:
            audit(s, action, detail)
    except Exception:
        pass  # le journal ne doit jamais bloquer la connexion


def clear():
    st.cache_data.clear()


# ---------------------------------------------------------------- lecture (en cache)
@st.cache_data(ttl=600, show_spinner=False)
def load_projects():
    q = text("""
        SELECT p.*, s.name AS sector, d.name AS domain, g.name AS programme, l.name AS locality, l.kind AS locality_kind,
               pr.name AS provider
        FROM projects p
        LEFT JOIN sectors s ON s.id = p.sector_id
        LEFT JOIN domains d ON d.id = p.domain_id
        LEFT JOIN programmes g ON g.id = p.programme_id
        LEFT JOIN localities l ON l.id = p.locality_id
        LEFT JOIN providers pr ON pr.id = p.provider_id
        ORDER BY p.id""")
    df = pd.read_sql(q, get_engine())
    for c in ("deadline", "provider_start", "provider_end", "created_at", "updated_at"):
        df[c] = pd.to_datetime(df[c])
    pp = load_project_partners()
    names = pp.groupby("project_id")["partner"].apply(lambda x: ", ".join(sorted(x))) if len(pp) else pd.Series(dtype=str)
    df["partners"] = df["id"].map(names).fillna("")
    return df


@st.cache_data(ttl=600, show_spinner=False)
def load_domains():
    df = pd.read_sql(text("""SELECT d.id, d.name, d.sector_id, s.name AS sector
                             FROM domains d JOIN sectors s ON s.id = d.sector_id ORDER BY s.name, d.name"""), get_engine())
    df["label"] = df.sector + " · " + df.name
    return df


@st.cache_data(ttl=600, show_spinner=False)
def load_activities():
    return pd.read_sql(text("SELECT year, month, rubric, value FROM activity_counts ORDER BY year, month"), get_engine())


def save_activity(year, month, rubric, value):
    with session() as s:
        a = s.query(ActivityCount).filter_by(year=int(year), month=int(month), rubric=rubric).first()
        if a:
            a.value = int(value)
        else:
            s.add(ActivityCount(year=int(year), month=int(month), rubric=rubric, value=int(value)))
        audit(s, "Activité courante", "%s %02d/%d : %d" % (rubric, month, year, value))
    clear()


@st.cache_data(ttl=600, show_spinner=False)
def load_project_partners():
    q = text("""SELECT pp.project_id, pa.id AS partner_id, pa.name AS partner
                FROM project_partners pp JOIN partners pa ON pa.id = pp.partner_id""")
    return pd.read_sql(q, get_engine())


@st.cache_data(ttl=600, show_spinner=False)
def load_ref(kind):
    tbl = REF[kind].__tablename__
    return pd.read_sql(text("SELECT * FROM %s ORDER BY name" % tbl), get_engine())


def load_logs(pid):
    q = text("SELECT logged_at, progress, status, note FROM progress_logs WHERE project_id=:p ORDER BY logged_at")
    df = pd.read_sql(q, get_engine(), params={"p": int(pid)})
    df["logged_at"] = pd.to_datetime(df["logged_at"])
    return df


def load_audit(limit=200):
    q = text("SELECT ts, action, detail FROM audit_log ORDER BY id DESC LIMIT :n")
    return pd.read_sql(q, get_engine(), params={"n": limit})


# ---------------------------------------------------------------- écriture
PROJECT_FIELDS = ["title", "description", "sector_id", "domain_id", "kind", "programme_id", "locality_id", "status", "progress",
                  "deadline", "pia_year", "pia_month", "porteur", "funding_label", "est_cost",
                  "indicator_name", "indicator_unit", "indicator_target", "indicator_value",
                  "provider_id", "provider_start", "provider_end", "provider_state"]


def _norm_status(status, progress):
    if progress >= 100:
        return "Réceptionné"
    if progress > 0 and status in ("Identifié", "Priorisé", "Programmé"):
        return "En cours"
    return status


def save_project(data, partner_ids, pid=None, note=""):
    with session() as s:
        if pid:
            p = s.get(Project, int(pid))
            old = (p.progress, p.status)
        else:
            p = Project()
            s.add(p)
            old = None
        for k in PROJECT_FIELDS:
            if k in data:
                setattr(p, k, data[k])
        p.progress = int(p.progress or 0)
        p.status = _norm_status(p.status, p.progress) if p.status != "Suspendu" else "Suspendu"
        p.updated_at = now()
        s.flush()
        s.query(ProjectPartner).filter(ProjectPartner.project_id == p.id).delete()
        for pa in set(partner_ids or []):
            s.add(ProjectPartner(project_id=p.id, partner_id=int(pa)))
        if old is None or old != (p.progress, p.status) or note:
            s.add(ProgressLog(project_id=p.id, logged_at=now(), progress=p.progress, status=p.status, note=note))
        audit(s, "Projet créé" if pid is None else "Projet modifié", "%s (%d %%, %s)" % (p.title, p.progress, p.status))
        new_id = p.id
    clear()
    return new_id


def quick_update(pid, progress, status, note=""):
    with session() as s:
        p = s.get(Project, int(pid))
        before = (p.progress, p.status)
        p.progress = int(progress)
        p.status = _norm_status(status, p.progress) if status != "Suspendu" else "Suspendu"
        p.updated_at = now()
        s.add(ProgressLog(project_id=p.id, logged_at=now(), progress=p.progress, status=p.status, note=note))
        audit(s, "Avancement mis à jour", "%s : %d %% (%s) → %d %% (%s)" % (p.title, before[0], before[1], p.progress, p.status))
    clear()


def update_fields(pid, **fields):
    with session() as s:
        p = s.get(Project, int(pid))
        for k, v in fields.items():
            setattr(p, k, v)
        p.updated_at = now()
        audit(s, "Projet modifié", "%s : %s" % (p.title, ", ".join(fields)))
    clear()


def delete_project(pid):
    with session() as s:
        p = s.get(Project, int(pid))
        title = p.title
        s.query(ProjectPartner).filter(ProjectPartner.project_id == p.id).delete()
        s.query(ProgressLog).filter(ProgressLog.project_id == p.id).delete()
        s.delete(p)
        audit(s, "Projet supprimé", title)
    clear()


def add_ref(kind, name, extra=None):
    name = (name or "").strip()
    if not name:
        return "Le nom est obligatoire."
    M = REF[kind]
    with session() as s:
        if s.query(M).filter(M.name == name).first():
            return "« %s » existe déjà." % name
        obj = M(name=name)
        for k, v in (extra or {}).items():
            setattr(obj, k, v)
        s.add(obj)
        audit(s, "Répertoire : ajout", "%s : %s" % (kind, name))
    clear()
    return None


def delete_ref(kind, rid):
    M = REF[kind]
    with session() as s:
        if kind == "partner":
            used = s.query(ProjectPartner).filter(ProjectPartner.partner_id == int(rid)).count()
        else:
            used = s.query(Project).filter(getattr(Project, REF_FK[kind]) == int(rid)).count()
        if used:
            return "Impossible : %d projet(s) utilisent cet élément." % used
        obj = s.get(M, int(rid))
        audit(s, "Répertoire : suppression", "%s : %s" % (kind, obj.name))
        s.delete(obj)
    clear()
    return None


def reset_demo():
    if is_real():
        raise RuntimeError("Réinitialisation impossible dans l'espace réel.")
    import seed
    with session() as s:
        for M in (ActivityCount, ProjectPartner, ProgressLog, Project, Domain, Partner, Provider, Locality, Programme, Sector):
            s.query(M).delete()
    seed.run()
    log_event("Démonstration réinitialisée")
    clear()
