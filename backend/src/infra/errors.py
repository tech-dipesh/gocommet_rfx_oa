import traceback

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

LABELS = {
    "start_at": "start time",
    "close_at": "close time",
    "forced_close_at": "forced close time",
    "pickup_date": "pickup date",
    "trigger_window": "trigger window",
    "min_decrement": "minimum decrement",
    "transit_days": "transit time",
    "valid_until": "quote validity",
    "rfq_id": "RFQ id",
}


class AppError(Exception):
    def __init__(self, status: int, error: str | dict[str, str]):
        self.status = status
        self.error = error


def article(word: str) -> str:
    return f"an {word}" if word[0] in "aeiou" else f"a {word}"


def friendly(err: dict) -> str:
    field = LABELS.get(str(err["loc"][-1]), str(err["loc"][-1]).replace("_", " "))
    ctx = err.get("ctx", {})
    match err["type"]:
        case "missing": return f"Please enter {article(field)}"
        case "value_error": return str(ctx["error"])
        case "greater_than_equal": return f"Please enter {article(field)} of at least {ctx['ge']}"
        case "string_too_short": return f"Please enter at least {ctx['min_length']} characters for the {field}"
        case "string_too_long": return f"Please keep the {field} under {ctx['max_length']} characters"
        case "enum": return f"Please enter a valid {field}, for example {ctx['expected'].split(',')[0]}"
        case "timezone_aware": return f"Please enter the {field} with a timezone, for example 2026-12-09T18:00:00+05:30"
        case _: return f"Please enter a valid {field}"


async def app_error(_req: Request, e: AppError):
    return JSONResponse({"error": e.error}, status_code=e.status)


async def invalid(_req: Request, e: RequestValidationError):
    errors = {str(err["loc"][-1]) if len(err["loc"]) > 1 else "body": friendly(err) for err in e.errors()}
    return JSONResponse({"error": errors}, status_code=422)


async def http_error(_req: Request, e: HTTPException):
    return JSONResponse({"error": str(e.detail).lower()}, status_code=e.status_code)


async def crash(_req: Request, e: Exception):
    traceback.print_exception(e)
    return JSONResponse({"error": "something went wrong"}, status_code=500)


def register(app: FastAPI):
    app.add_exception_handler(AppError, app_error)
    app.add_exception_handler(RequestValidationError, invalid)
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(Exception, crash)
