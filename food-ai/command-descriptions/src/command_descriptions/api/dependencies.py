from fastapi import Request
from ..application.command_description_service import CommandDescriptionService

def get_command_description_service(request: Request) -> CommandDescriptionService:
    return request.app.state.command_description_service
