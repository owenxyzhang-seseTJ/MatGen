"""FastAPI routers, split by domain from main.py."""

from .structures import router as structures_router
from .projects import router as projects_router
from .sessions import router as sessions_router
from .agent import router as agent_router
from .tools import router as tools_router
from .ssh import router as ssh_router
from .auth import router as auth_router
from .settings import router as settings_router
from .misc import router as misc_router
from .research import router as research_router
from .skills import router as skills_router

__all__ = [
    'structures_router',
    'projects_router',
    'sessions_router',
    'agent_router',
    'tools_router',
    'ssh_router',
    'auth_router',
    'settings_router',
    'misc_router',
    'research_router',
    'skills_router',
]
