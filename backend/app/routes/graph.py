"""Interactive graphing API route."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.requests import GraphRequest
from app.schemas.responses import GraphResponse
from app.services.graph_service import generate_graph_data
from app.utils.validation import MathTimeoutError, MathValidationError

router = APIRouter(prefix="/api", tags=["Graphing"])


@router.post("/graph", response_model=GraphResponse)
def graph_endpoint(req: GraphRequest) -> GraphResponse:
    try:
        return generate_graph_data(
            expressions=req.expressions,
            x_min=req.x_min,
            x_max=req.x_max,
            num_points=req.num_points,
        )
    except MathTimeoutError as exc:
        raise HTTPException(status_code=408, detail=str(exc)) from exc
    except MathValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
