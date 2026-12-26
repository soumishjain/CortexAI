import asyncio
import json
import logging

from contextlib import suppress

from fastapi import HTTPException
from sse_starlette.sse import EventSourceResponse

from src.core.events import event_queue
from src.core.exceptions import ContextBudgetExceeded


logger = logging.getLogger(__name__)


def stream_operation(operation):

    async def event_generator():

        queue = asyncio.Queue(maxsize=100)

        async def execute():

            token = event_queue.set(queue)

            try:

                await queue.put({
                    "event": "execution_started",
                    "data": {
                        "message": "Processing your request."
                    },
                })

                result = await operation()

                await queue.put({
                    "event": "result",
                    "data": result,
                })

            except asyncio.CancelledError:
                raise

            except HTTPException as exc:

                await queue.put({
                    "event": "execution_error",
                    "data": {
                        "message": str(exc.detail),
                        "status_code": exc.status_code,
                    },
                })

            except ContextBudgetExceeded as exc:

                await queue.put({
                    "event": "execution_error",
                    "data": {
                        "message": str(exc),
                        "status_code": 413,
                    },
                })

            except ValueError as exc:

                await queue.put({
                    "event": "execution_error",
                    "data": {
                        "message": str(exc),
                        "status_code": 400,
                    },
                })

            except Exception:

                logger.exception("Streaming operation failed")

                await queue.put({
                    "event": "execution_error",
                    "data": {
                        "message": "Execution failed.",
                        "status_code": 502,
                    },
                })

            finally:
                event_queue.reset(token)

        task = asyncio.create_task(execute())

        try:

            while True:

                item = await queue.get()

                yield {
                    "event": item["event"],
                    "data": json.dumps(
                        item["data"],
                        default=str,
                        ensure_ascii=False,
                    ),
                }

                if item["event"] in {
                    "result",
                    "execution_error",
                }:
                    break

        finally:

            if not task.done():
                task.cancel()

            with suppress(asyncio.CancelledError):
                await task

    return EventSourceResponse(
        event_generator(),
        ping=15,
        send_timeout=30,
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )