import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger("clinic")


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    view_name = context["view"].__class__.__name__ if context.get("view") else "UnknownView"

    if response is not None:
        logger.warning(f"Handled API error in {view_name} ({response.status_code}): {response.data}")
        return Response(
            {
                "success": False,
                "status_code": response.status_code,
                "errors": response.data,
            },
            status=response.status_code,
        )

    logger.exception(f"Unhandled server error in {view_name}: {exc}")
    return Response(
        {
            "success": False,
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "errors": {"detail": "An unexpected internal server error occurred."},
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )