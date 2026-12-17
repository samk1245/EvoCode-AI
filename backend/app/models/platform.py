"""SQLAlchemy models for multi-user authentication, workspaces, AI studio, projects, and telemetry."""
from datetime import datetime, timezone
import json
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from backend.app.db.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


DEFAULT_PREFERENCES = {
    "theme": "midnight-graphite",
    "editorTheme": "evocode-midnight-graphite",
    "fontSize": 13,
    "explanationMode": "expert",
    "defaultLanguage": "python",
    "reducedMotion": False,
    "showMinimap": False,
}


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_uuid, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="developer", nullable=False, index=True)  # admin | developer | viewer
    is_active = Column(Boolean, default=True, nullable=False)
    avatar_color = Column(String(30), default="from-cyan-500 to-indigo-500")
    bio = Column(Text, default="")
    preferences_json = Column(Text, default=lambda: json.dumps(DEFAULT_PREFERENCES))

    # Usage tracking
    ai_requests_count = Column(Integer, default=0, nullable=False)
    executions_count = Column(Integer, default=0, nullable=False)
    projects_count = Column(Integer, default=0, nullable=False)
    tokens_estimated = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime, default=_utcnow, nullable=False)
    last_login_at = Column(DateTime, nullable=True)

    projects = relationship("Project", back_populates="owner", cascade="all, delete-orphan")
    snippets = relationship("CodeSnippet", back_populates="owner", cascade="all, delete-orphan")
    conversations = relationship("AIConversation", back_populates="owner", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")

    def get_preferences(self) -> dict:
        try:
            prefs = json.loads(self.preferences_json or "{}")
            return {**DEFAULT_PREFERENCES, **prefs}
        except Exception:
            return dict(DEFAULT_PREFERENCES)


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(String(36), primary_key=True, default=_uuid, index=True)
    name = Column(String(120), nullable=False)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    description = Column(Text, default="")
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    members = relationship("WorkspaceMember", back_populates="workspace", cascade="all, delete-orphan")
    invites = relationship("WorkspaceInvite", back_populates="workspace", cascade="all, delete-orphan")
    activities = relationship("WorkspaceActivity", back_populates="workspace", cascade="all, delete-orphan")


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"
    __table_args__ = (UniqueConstraint("workspace_id", "user_id", name="uq_workspace_member"),)

    id = Column(String(36), primary_key=True, default=_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    role = Column(String(20), default="editor", nullable=False)  # owner | editor | viewer
    joined_at = Column(DateTime, default=_utcnow, nullable=False)

    workspace = relationship("Workspace", back_populates="members")
    user = relationship("User")


class WorkspaceInvite(Base):
    __tablename__ = "workspace_invites"

    id = Column(String(36), primary_key=True, default=_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"), nullable=False, index=True)
    email = Column(String(255), nullable=False, index=True)
    role = Column(String(20), default="editor", nullable=False)
    invited_by_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    status = Column(String(20), default="pending", nullable=False)  # pending | accepted | declined
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    workspace = relationship("Workspace", back_populates="invites")
    invited_by = relationship("User")


class WorkspaceActivity(Base):
    __tablename__ = "workspace_activities"

    id = Column(String(36), primary_key=True, default=_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"), nullable=False, index=True)
    actor_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    action = Column(String(120), nullable=False)
    detail = Column(Text, default="")
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    workspace = relationship("Workspace", back_populates="activities")
    actor = relationship("User")


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=_uuid, index=True)
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"), nullable=True, index=True)
    name = Column(String(160), nullable=False)
    description = Column(Text, default="")
    language = Column(String(40), default="python", nullable=False)
    framework = Column(String(80), default="fastapi", nullable=False)
    tech_stack_json = Column(Text, default="[]")
    status = Column(String(30), default="planning", nullable=False)  # planning | scaffolding | active | completed
    completion_pct = Column(Integer, default=25, nullable=False)
    visibility = Column(String(20), default="private", nullable=False)  # private | workspace

    file_tree_json = Column(Text, default="[]")
    readme_md = Column(Text, default="")
    schema_sql = Column(Text, default="")
    api_spec_json = Column(Text, default="[]")
    milestones_json = Column(Text, default="[]")

    created_at = Column(DateTime, default=_utcnow, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    owner = relationship("User", back_populates="projects")


class CodeSnippet(Base):
    __tablename__ = "code_snippets"

    id = Column(String(36), primary_key=True, default=_uuid, index=True)
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"), nullable=True, index=True)
    title = Column(String(160), nullable=False)
    description = Column(Text, default="")
    language = Column(String(40), default="python", nullable=False)
    code = Column(Text, nullable=False)
    tags_json = Column(Text, default="[]")
    is_favorite = Column(Boolean, default=False, nullable=False)
    visibility = Column(String(20), default="private", nullable=False)
    created_at = Column(DateTime, default=_utcnow, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    owner = relationship("User", back_populates="snippets")


class AIConversation(Base):
    __tablename__ = "ai_conversations"

    id = Column(String(36), primary_key=True, default=_uuid, index=True)
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id"), nullable=True, index=True)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=True)
    title = Column(String(200), nullable=False)
    mode = Column(String(40), default="generate", nullable=False)
    language = Column(String(40), default="python", nullable=False)
    visibility = Column(String(20), default="private", nullable=False)
    created_at = Column(DateTime, default=_utcnow, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    owner = relationship("User", back_populates="conversations")
    messages = relationship("AIMessage", back_populates="conversation", cascade="all, delete-orphan")


class AIMessage(Base):
    __tablename__ = "ai_messages"

    id = Column(String(36), primary_key=True, default=_uuid)
    conversation_id = Column(String(36), ForeignKey("ai_conversations.id"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user | assistant | system
    content = Column(Text, nullable=False)
    code_output = Column(Text, default="")
    compare_variant = Column(Text, default="")
    engine_mode = Column(String(40), default="static_ast")
    model_used = Column(String(80), default="ast-engine")
    metadata_json = Column(Text, default="{}")
    latency_ms = Column(Integer, default=0)
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    conversation = relationship("AIConversation", back_populates="messages")


class PromptTemplate(Base):
    __tablename__ = "prompt_templates"

    id = Column(String(36), primary_key=True, default=_uuid)
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    title = Column(String(160), nullable=False)
    category = Column(String(60), default="general", nullable=False)
    mode = Column(String(40), default="generate", nullable=False)
    language = Column(String(40), default="python", nullable=False)
    prompt_text = Column(Text, nullable=False)
    is_system = Column(Boolean, default=False, nullable=False)
    usage_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=_utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(40), default="system", nullable=False)  # run | security | workspace | system
    is_read = Column(Boolean, default=False, nullable=False)
    link_tab = Column(String(40), default="dashboard")
    created_at = Column(DateTime, default=_utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class CodeRevision(Base):
    __tablename__ = "code_revisions"

    id = Column(String(36), primary_key=True, default=_uuid, index=True)
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id"), nullable=True, index=True)
    conversation_id = Column(String(36), ForeignKey("ai_conversations.id"), nullable=True, index=True)
    title = Column(String(160), nullable=False)
    language = Column(String(40), default="python", nullable=False)
    file_path = Column(String(200), default="main.py", nullable=False)
    code = Column(Text, nullable=False)
    quality_score = Column(Integer, nullable=True)
    complexity_summary = Column(String(120), default="")
    change_note = Column(String(300), default="")
    created_at = Column(DateTime, default=_utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(60), default="system")
    resource_id = Column(String(100), nullable=True)
    status = Column(String(20), default="success")  # success | error | denied
    details_json = Column(Text, default="{}")
    duration_ms = Column(Integer, default=0)
    created_at = Column(DateTime, default=_utcnow, nullable=False)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    token_hash = Column(String(128), nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=_utcnow, nullable=False)
