"""Compatibility entry point. The canonical application lives under src/chef_recommendations."""

from chef_recommendations.api.main import app

__all__ = ["app"]
