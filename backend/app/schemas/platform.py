"""Pydantic schemas for authentication, users, projects, AI Studio, workspaces, and devtools."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth & Users ---
class UserRegisterRequest(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")
    full_name: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    email_or_username: str
    password: str


class UserPreferencesUpdate(BaseModel):
    theme: Optional[str] = None
    editorTheme: Optional[str] = None
    fontSize: Optional[int] = Field(None, ge=10, le=22)
    explanationMode: Optional[str] = None
    defaultLanguage: Optional[str] = None
    reducedMotion: Optional[bool] = None
    showMinimap: Optional[bool] = None


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    bio: Optional[str] = Field(None, max_length=500)
    avatar_color: Optional[str] = None
    preferences: Optional[UserPreferencesUpdate] = None


class UserPublicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    username: str
    full_name: str
    role: str
    is_active: bool
    avatar_color: str
    bio: str
    preferences: Dict[str, Any]
    ai_requests_count: int
    executions_count: int
    projects_count: int
    tokens_estimated: int
    created_at: datetime
    last_login_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublicResponse


class AdminUserUpdateRequest(BaseModel):
    role: Optional[str] = Field(None, pattern=r"^(admin|developer|viewer)$")
    is_active: Optional[bool] = None


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    email: EmailStr
    reset_token: str = Field(..., min_length=6, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class AccountDeleteRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=128)


# --- AI Code Studio & Prompt Workspace ---
class AIStudioRequest(BaseModel):
    mode: str = Field(
        ...,
        description="generate | debug | explain | optimize | convert | docs | tests | review | security | refactor",
    )
    prompt: str = Field(..., min_length=1, max_length=8000)
    code: str = Field("", max_length=100_000)
    language: str = Field("python", max_length=40)
    target_language: Optional[str] = Field(None, max_length=40)
    explanation_level: str = Field("expert", pattern=r"^(beginner|expert)$")
    conversation_id: Optional[str] = None
    project_id: Optional[str] = None
    workspace_id: Optional[str] = None
    compare_mode: bool = False
    error_trace: Optional[str] = None
    project_files: Optional[List[Dict[str, str]]] = None


class CodeRevisionCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    language: str = Field("python", max_length=40)
    file_path: str = Field("main.py", max_length=200)
    code: str = Field(..., min_length=1, max_length=100_000)
    change_note: str = Field("", max_length=300)
    project_id: Optional[str] = None
    conversation_id: Optional[str] = None


class CodeDiffRequest(BaseModel):
    base_code: str = Field(..., max_length=100_000)
    target_code: str = Field(..., max_length=100_000)
    base_label: str = Field("Version A", max_length=80)
    target_label: str = Field("Version B", max_length=80)
    language: str = Field("python", max_length=40)


class PromptTemplateCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=160)
    category: str = Field("general", max_length=60)
    mode: str = Field("generate", max_length=40)
    language: str = Field("python", max_length=40)
    prompt_text: str = Field(..., min_length=5, max_length=4000)


# --- Sandbox Code Execution ---
class SandboxExecuteRequest(BaseModel):
    language: str = Field("python", max_length=30)
    code: str = Field(..., min_length=1, max_length=100_000)
    stdin_data: Optional[str] = Field("", max_length=10_000)
    entrypoint: Optional[str] = None
    test_code: Optional[str] = None


class CodeFormatRequest(BaseModel):
    language: str = "python"
    code: str = Field(..., max_length=100_000)


# --- Projects & AI Project Builder ---
class ProjectGenerateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=5, max_length=4000)
    project_type: str = Field("fullstack", description="fullstack | backend | frontend | cli | data")
    language: str = Field("python", max_length=40)
    framework: str = Field("fastapi", max_length=60)
    workspace_id: Optional[str] = None
    include_docker: bool = True
    include_tests: bool = True


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = Field(None, pattern=r"^(planning|scaffolding|active|completed)$")
    completion_pct: Optional[int] = Field(None, ge=0, le=100)
    file_tree: Optional[List[Dict[str, Any]]] = None
    readme_md: Optional[str] = None
    schema_sql: Optional[str] = None
    milestones: Optional[List[Dict[str, Any]]] = None
    visibility: Optional[str] = Field(None, pattern=r"^(private|workspace)$")


# --- Snippets ---
class SnippetCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    description: str = Field("", max_length=1000)
    language: str = Field("python", max_length=40)
    code: str = Field(..., min_length=1, max_length=100_000)
    tags: List[str] = []
    workspace_id: Optional[str] = None
    visibility: str = Field("private", pattern=r"^(private|workspace)$")


class SnippetUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    language: Optional[str] = None
    code: Optional[str] = None
    tags: Optional[List[str]] = None
    is_favorite: Optional[bool] = None


# --- Workspaces ---
class WorkspaceCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str = Field("", max_length=1000)


class WorkspaceInviteRequest(BaseModel):
    email: EmailStr
    role: str = Field("editor", pattern=r"^(editor|viewer)$")


# --- DevTools ---
class GitHubAnalyzeRequest(BaseModel):
    repo_url_or_slug: str = Field(..., min_length=3, max_length=200)


class SqlAssistRequest(BaseModel):
    sql: str = Field(..., min_length=1, max_length=20_000)
    schema_sql: Optional[str] = Field("", max_length=20_000)
    execute_in_memory: bool = True


class RegexTestRequest(BaseModel):
    pattern: str = Field(..., max_length=2000)
    test_text: str = Field(..., max_length=50_000)
    flags: str = Field("", max_length=10)
    replacement: Optional[str] = None


class JsonToolRequest(BaseModel):
    raw_json: str = Field(..., max_length=200_000)
    sort_keys: bool = False
    indent: int = Field(2, ge=0, le=8)
    generate_types: bool = True


class ReadmeGenerateRequest(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=120)
    description: str = Field(..., min_length=3, max_length=4000)
    tech_stack: List[str] = []
    features: List[str] = []
    install_cmd: str = ""
    run_cmd: str = ""


class ApiDocGenerateRequest(BaseModel):
    source_code: str = Field(..., min_length=1, max_length=100_000)
    title: str = "Service API Documentation"
    base_url: str = "/api/v1"


class GitAssistRequest(BaseModel):
    goal: str = Field(..., min_length=2, max_length=1000)
    branch: str = "main"


class InterviewEvaluateRequest(BaseModel):
    challenge_id: str
    code: str = Field(..., min_length=1, max_length=50_000)


class RoadmapGenerateRequest(BaseModel):
    track: str = Field("backend", description="backend | frontend | ai_ml | algorithms | devops | fullstack")
    experience_level: str = Field("intermediate", pattern=r"^(beginner|intermediate|advanced)$")
    hours_per_week: int = Field(8, ge=1, le=60)
