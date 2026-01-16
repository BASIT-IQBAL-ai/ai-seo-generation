"""FastAPI dependencies for dependency injection."""

from typing import Annotated

from fastapi import Depends

from app.config import Settings, get_settings
from app.services.llm_service import LLMService
from app.services.serp_service import SerpService


def get_serp_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> SerpService:
    """Get SerpAPI service instance."""
    return SerpService(
        api_key=settings.serpapi_api_key,
        base_url=settings.serpapi_base_url,
    )


def get_llm_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LLMService:
    """Get LLM service instance."""
    return LLMService(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        temperature=settings.openai_temperature,
    )


# Type aliases for cleaner dependency injection
SettingsDep = Annotated[Settings, Depends(get_settings)]
SerpServiceDep = Annotated[SerpService, Depends(get_serp_service)]
LLMServiceDep = Annotated[LLMService, Depends(get_llm_service)]
